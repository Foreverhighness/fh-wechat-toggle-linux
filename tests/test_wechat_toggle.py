# SPDX-License-Identifier: MIT OR Apache-2.0
import importlib.util
import io
import os
import shlex
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from importlib.machinery import SourceFileLoader
from pathlib import Path
from unittest.mock import Mock, patch

# Set before importing GI: tests must never write the user's desktop settings.
os.environ["GSETTINGS_BACKEND"] = "memory"
SCRIPT = Path(__file__).resolve().parents[1] / "wechat-toggle"
loader = SourceFileLoader("wechat_toggle", str(SCRIPT))
spec = importlib.util.spec_from_loader(loader.name, loader)
assert spec is not None
toggle = importlib.util.module_from_spec(spec)
sys.modules[loader.name] = toggle
loader.exec_module(toggle)


class ToggleTests(unittest.TestCase):
    def test_one_request_for_each_window_state(self) -> None:
        for minimized, active in ((False, True), (False, False), (True, False), (True, True)):
            with self.subTest(minimized=minimized, active=active):
                window = toggle.Window(10, 20, minimized, active)
                desktop = Mock(main_window=Mock(return_value=window))
                with patch.object(toggle, "wechat_tray") as tray:
                    toggle.handle(desktop)
                tray.assert_not_called()
                if active and not minimized:
                    desktop.request.assert_called_once_with(
                        window, "_NET_CLOSE_WINDOW", [toggle.X.CurrentTime, 2, 0, 0, 0]
                    )
                    desktop.activate.assert_not_called()
                else:
                    desktop.activate.assert_called_once_with(window)
                    desktop.request.assert_not_called()

    def test_does_not_close_a_window_that_lost_focus(self) -> None:
        desktop = Mock()
        desktop.main_window.side_effect = [
            toggle.Window(10, 20, False, True),
            toggle.Window(10, 20, False, False),
        ]
        toggle.handle(desktop)
        desktop.request.assert_not_called()
        desktop.activate.assert_not_called()

    def test_tray_restore_and_stopped_noop(self) -> None:
        for item in (None, toggle.TrayItem(":1.42", "/Tray")):
            with self.subTest(item=item):
                desktop = Mock(main_window=Mock(return_value=None))
                desktop.server_time.return_value = 123
                with (
                    patch.object(toggle, "wechat_tray", return_value=item),
                    patch.object(toggle, "show_from_tray") as show,
                ):
                    toggle.handle(desktop)
                if item is None:
                    show.assert_not_called()
                    desktop.server_time.assert_not_called()
                else:
                    show.assert_called_once_with(item, 123)
                desktop.request.assert_not_called()
                desktop.activate.assert_not_called()

    def test_status_never_changes_the_desktop(self) -> None:
        cases = (
            (None, None),
            (None, toggle.TrayItem(":1.42", "/Tray")),
            (toggle.Window(10, 20, True, False), None),
            (toggle.Window(10, 20, False, False), None),
            (toggle.Window(10, 20, False, True), None),
        )
        for window, tray in cases:
            with self.subTest(window=window, tray=tray):
                desktop = Mock(main_window=Mock(return_value=window))
                output = io.StringIO()
                with (
                    patch.object(toggle, "wechat_tray", return_value=tray),
                    patch.object(toggle, "show_from_tray") as show,
                    redirect_stdout(output),
                ):
                    toggle.handle(desktop, status=True)
                self.assertTrue(output.getvalue().strip())
                show.assert_not_called()
                desktop.request.assert_not_called()
                desktop.activate.assert_not_called()
                desktop.server_time.assert_not_called()

    def test_executable_discovery_and_process_identity(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            binary = Path(directory) / "weixin"
            binary.symlink_to(sys.executable)
            with patch.dict(os.environ, {"PATH": directory}):
                executable = toggle.resolve_executable(None)
                self.assertEqual(executable, Path(sys.executable).resolve())
                self.assertTrue(toggle.is_wechat_pid(os.getpid(), executable))
                self.assertFalse(toggle.is_wechat_pid(-1, executable))
                self.assertEqual(toggle.resolve_executable(str(binary)), executable)
                with self.assertRaisesRegex(RuntimeError, "找不到微信"):
                    toggle.resolve_executable("missing-wechat")

    def test_only_enabled_visible_show_menu_is_clicked(self) -> None:
        item = toggle.TrayItem(":1.42", "/Tray")
        entries = [
            (1, {"label": "Show", "enabled": False}, []),
            (2, {"label": "Show", "visible": False}, []),
            (3, {"label": "Quit"}, []),
            (4, {"label": "&显示微信"}, []),
        ]
        bus = Mock()
        with (
            patch.object(toggle, "bus_call", side_effect=[("/Menu",), (1, (0, {}, entries))]),
            patch.object(toggle.Gio, "bus_get_sync", return_value=bus),
        ):
            toggle.show_from_tray(item, 123)
        bus.send_message.assert_called_once()
        message = bus.send_message.call_args.args[0]
        self.assertEqual(message.get_destination(), item.owner)
        self.assertEqual(message.get_path(), "/Menu")
        self.assertEqual(message.get_body().unpack(), (4, "clicked", 0, 123))
        self.assertTrue(message.get_flags() & toggle.Gio.DBusMessageFlags.NO_AUTO_START)
        bus.flush_sync.assert_called_once()

    def test_missing_show_menu_sends_no_action(self) -> None:
        with (
            patch.object(toggle, "bus_call", side_effect=[("/Menu",), (1, (0, {}, []))]),
            patch.object(toggle.Gio, "bus_get_sync") as bus,
            self.assertRaisesRegex(RuntimeError, "找不到可用的 Show"),
        ):
            toggle.show_from_tray(toggle.TrayItem(":1.42", "/Tray"), 123)
        bus.assert_not_called()


class ShortcutTests(unittest.TestCase):
    def setUp(self) -> None:
        self.parent, self.schema = toggle.shortcut_settings()
        self.parent.set_strv("custom-keybindings", [])
        self.entry = toggle.Gio.Settings.new_with_path(self.schema, toggle.KEYBINDING_PATH)
        for key in ("name", "command", "binding"):
            self.entry.reset(key)
        self.output = redirect_stdout(io.StringIO())
        self.output.__enter__()
        self.addCleanup(self.output.__exit__, None, None, None)

    def test_install_reinstall_and_uninstall(self) -> None:
        executable = Path("/opt/WeChat Test/wechat")
        toggle.install(toggle.DEFAULT_SHORTCUT, executable)
        toggle.install("<Control><Alt>e", executable)
        self.assertEqual(self.parent.get_strv("custom-keybindings"), [toggle.KEYBINDING_PATH])
        self.assertEqual(
            shlex.split(self.entry.get_string("command")),
            [str(SCRIPT), "--executable", str(executable)],
        )
        self.assertEqual(self.entry.get_string("binding"), "<Control><Alt>e")
        toggle.uninstall()
        self.assertEqual(self.parent.get_strv("custom-keybindings"), [])
        self.assertEqual(self.entry.get_string("command"), "")
        toggle.uninstall()

    def test_conflicting_command_is_never_overwritten(self) -> None:
        path = toggle.KEYBINDING_PATH.replace("wechat-toggle/", "custom0/")
        other = toggle.Gio.Settings.new_with_path(self.schema, path)
        other.set_string("name", "Other WeChat utility")
        other.set_string("command", "/opt/wechat-backup")
        other.set_string("binding", toggle.DEFAULT_SHORTCUT)
        self.parent.set_strv("custom-keybindings", [path])
        with self.assertRaisesRegex(RuntimeError, "已用于"):
            toggle.install("<Alt><Control>w", None)
        self.assertEqual(other.get_string("command"), "/opt/wechat-backup")
        self.assertEqual(self.parent.get_strv("custom-keybindings"), [path])
        toggle.uninstall()
        self.assertEqual(self.parent.get_strv("custom-keybindings"), [path])

    def test_owned_path_with_foreign_command_is_preserved(self) -> None:
        self.entry.set_string("command", "/opt/other/wechat-toggle")
        self.parent.set_strv("custom-keybindings", [toggle.KEYBINDING_PATH])
        with self.assertRaisesRegex(RuntimeError, "已被其他命令使用"):
            toggle.install(toggle.DEFAULT_SHORTCUT, None)
        with self.assertRaisesRegex(RuntimeError, "由其他命令使用"):
            toggle.uninstall()
        self.assertEqual(self.entry.get_string("command"), "/opt/other/wechat-toggle")
        self.assertEqual(self.parent.get_strv("custom-keybindings"), [toggle.KEYBINDING_PATH])

    def test_invalid_shortcut_writes_nothing(self) -> None:
        with self.assertRaisesRegex(RuntimeError, "无效的快捷键"):
            toggle.install("not a shortcut", None)
        self.assertEqual(self.parent.get_strv("custom-keybindings"), [])
        self.assertEqual(self.entry.get_string("command"), "")


if __name__ == "__main__":
    unittest.main()
