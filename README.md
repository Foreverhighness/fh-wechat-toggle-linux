# WeChat Toggle for Linux

用一个快捷键切换 Linux 微信主窗口的显示和隐藏。默认快捷键为 **Ctrl+Alt+W**，可自行修改。

| 微信状态 | 按下快捷键后的操作 |
| --- | --- |
| 主窗口在前台 | 发送关闭窗口请求，由微信收起到托盘 |
| 主窗口在后台或已最小化 | 请求置前并激活 |
| 主窗口已收起到托盘 | 触发托盘菜单的 Show / 显示微信 |
| 未运行或尚未就绪 | 不做操作，不启动微信 |

每次按键读取当前状态，最多发送一次操作请求；没有常驻进程，不读取聊天记录，不发送网络请求。

## 支持范围

- Linux、Python 3.10+、**GNOME 的 X11 会话**。不支持 Wayland，也不承诺支持其他桌面。
- 原生 Linux 微信，主窗口使用 `wechat`、`weixin` 或 `微信` 标识。未验证 Wine、Flatpak、Snap 和 AppImage 版本。
- 系统托盘需要支持 StatusNotifierItem 和 D-Bus Menu；GNOME 通常通过 AppIndicator 扩展提供。
- 微信需要配置为**关闭主窗口后继续在托盘运行**。本工具发送的是关闭请求，最终是否退出由微信决定。
- 托盘恢复依赖中英文的 Show / 显示微信菜单。窗口管理器可能阻止自动聚焦，此时再按一次快捷键即可请求置前。

## 安装

Ubuntu / Debian 系统依赖：

```sh
sudo apt install python3 python3-gi python3-xlib gir1.2-gtk-3.0 gnome-settings-daemon
```

如果桌面没有托盘支持，安装并在 GNOME 扩展管理器中启用 AppIndicator：

```sh
sudo apt install gnome-shell-extension-appindicator
```

在 GNOME X11 桌面的终端中，以普通用户运行：

```sh
git clone https://github.com/Foreverhighness/fh-wechat-toggle-linux.git
cd fh-wechat-toggle-linux
./install.sh
```

脚本安装到 `~/.local/bin/wechat-toggle`，并绑定 Ctrl+Alt+W。快捷键使用绝对路径，不要求 `~/.local/bin` 已加入 `PATH`。安装脚本不自动安装软件包，请勿用 `sudo` 运行它。

自定义快捷键和微信二进制位置：

```sh
./install.sh --shortcut '<Control><Alt>e' --executable /path/to/wechat
```

`--executable` 支持命令名或文件路径，安装时会保存到快捷键命令中。未指定时，每次运行按顺序从 `PATH` 查找 `wechat`、`weixin`，不绑定某个用户目录或固定的微信安装位置。路径必须指向实际微信二进制文件或其符号链接；若启动命令是包装脚本，请显式指定它最终启动的二进制文件。

只安装脚本、稍后手动绑定快捷键：

```sh
./install.sh --no-shortcut
~/.local/bin/wechat-toggle --install
```

可通过 `PREFIX=/absolute/prefix ./install.sh` 安装到其他前缀下的 `bin` 目录。重复安装会更新同一安装位置的快捷键；如果目标按键已被其他自定义快捷键占用，会报错并保留原绑定。修改安装前缀前，请先移除旧位置登记的快捷键。

## 使用与排查

```sh
~/.local/bin/wechat-toggle --status   # 只查询，不切换窗口
~/.local/bin/wechat-toggle            # 切换一次
~/.local/bin/wechat-toggle --help
```

临时指定微信位置也可以使用环境变量：

```sh
WECHAT_TOGGLE_EXECUTABLE=/path/to/wechat ~/.local/bin/wechat-toggle --status
```

桌面快捷键不一定继承终端环境变量，推荐通过 `./install.sh --executable ...` 持久保存设置。

- 提示需要 X11：在登录界面选择 GNOME / Ubuntu on Xorg，然后重新登录。
- 显示“未运行或尚未就绪”：先手动启动微信，确认 `--executable` 指向正在运行的二进制文件，并检查托盘扩展是否启用。
- 找不到 Show：确认微信版本及托盘菜单语言；当前只识别脚本中列出的中英文显示菜单。
- 快捷键没有反应：先在终端运行脚本查看报错，再检查 GNOME 键盘设置。安装器检测自定义快捷键冲突；系统快捷键和扩展的绑定仍需在桌面设置中检查。

脚本通过 `/usr/bin/python3` 使用发行版提供的 PyGObject，避免终端虚拟环境影响运行。其他发行版请安装相应的 Python、PyGObject、python-xlib、GTK 3 和 GNOME 设置包。

## 卸载

先移除快捷键，再删除脚本；自定义安装位置请替换对应路径：

```sh
~/.local/bin/wechat-toggle --uninstall
rm -- ~/.local/bin/wechat-toggle
```

也可以直接在 GNOME「设置 → 键盘 → 自定义快捷键」中移除 WeChat Toggle。

## 开发检查

安装上述系统依赖和 [uv](https://docs.astral.sh/uv/getting-started/installation/) 后：

```sh
uv venv --system-site-packages --python /usr/bin/python3
uv pip install --python .venv/bin/python --no-deps pygobject-stubs python-xlib six
uvx ruff check .
uvx ruff format --check .
uvx ty check --python .venv wechat-toggle tests
.venv/bin/python -m unittest discover -s tests -v
sh -n install.sh
```

`pygobject-stubs` 为动态的 GI 模块提供类型声明，`pyproject.toml` 将声明版本配置为 GTK 3；`--no-deps` 让运行时继续使用系统 PyGObject，无需编译 GTK 依赖。测试用内存设置后端和模拟窗口 / D-Bus 调用，验证切换行为、进程识别与快捷键冲突，不修改桌面设置。真实窗口的收起、恢复和聚焦仍需在支持的桌面上手动验证。

## 许可证

与 Rust 一样，使用 **MIT OR Apache-2.0** 双许可证，你可以任选其一：

- [MIT](LICENSE-MIT)
- [Apache License 2.0](LICENSE-APACHE)

本项目与腾讯、微信没有关联。
