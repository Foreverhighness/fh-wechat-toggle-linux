# WeChat Toggle for Linux

用 **Ctrl+Alt+W** 切换 Linux 微信主窗口的显示和隐藏，支持自定义快捷键。

| 微信状态 | 按下快捷键后的操作 |
| --- | --- |
| 主窗口在前台 | 发送关闭窗口请求，由微信收起到托盘 |
| 主窗口在后台或已最小化 | 请求置前并激活 |
| 主窗口已收起到托盘 | 触发托盘菜单的 Show / 显示微信 |
| 未运行或尚未就绪 | 不做操作，不启动微信 |

## 环境要求

- Python 3.10+、**GNOME X11**；不支持 Wayland。
- 原生 Linux 微信，关闭主窗口后需继续在托盘运行。未验证 Wine、Flatpak、Snap 和 AppImage 版本。
- 支持 AppIndicator 的系统托盘，以及中英文的 Show / 显示微信菜单。

## 安装

Ubuntu / Debian 系统依赖：

```sh
sudo apt install python3 python3-gi python3-xlib gir1.2-gtk-3.0 gnome-settings-daemon
```

桌面没有托盘支持时，安装并启用 AppIndicator 扩展：

```sh
sudo apt install gnome-shell-extension-appindicator
```

以普通用户运行，不要使用 `sudo`：

```sh
git clone https://github.com/Foreverhighness/fh-wechat-toggle-linux.git
cd fh-wechat-toggle-linux
./install.sh
```

默认安装到 `~/.local/bin/wechat-toggle`，并以绝对路径绑定快捷键。重复安装会更新该绑定；其他自定义快捷键占用目标按键时会报错。

## 配置

自定义快捷键和微信二进制位置：

```sh
./install.sh --shortcut '<Control><Alt>e' --executable /path/to/wechat
```

默认从 `PATH` 查找 `wechat`、`weixin`。`--executable` 可指定命令名或路径，需指向实际二进制文件或其符号链接，不能是启动包装脚本。

仅复制脚本、稍后绑定：

```sh
./install.sh --no-shortcut
~/.local/bin/wechat-toggle --install
```

`PREFIX=/absolute/prefix ./install.sh` 可修改安装前缀。更换位置前，先用旧脚本的 `--uninstall` 移除绑定。

也可用环境变量 `WECHAT_TOGGLE_EXECUTABLE` 指定微信位置。桌面快捷键不一定继承终端环境变量；安装时传入 `--executable` 可将路径保存到绑定中。

## 使用与排查

```sh
~/.local/bin/wechat-toggle --status   # 只查询，不切换窗口
~/.local/bin/wechat-toggle            # 切换一次
~/.local/bin/wechat-toggle --help
```

- 提示需要 X11：在登录界面选择 GNOME / Ubuntu on Xorg。
- 已运行却未识别：检查二进制路径和托盘扩展；找不到 Show 时检查托盘菜单语言。
- 恢复后未聚焦：窗口管理器可能阻止自动聚焦，再按一次快捷键。
- 按键无反应：在终端运行脚本查看报错，并检查 GNOME 系统快捷键和扩展是否占用该按键；安装器只检测自定义快捷键冲突。

## 卸载

先移除快捷键，再删除脚本：

```sh
~/.local/bin/wechat-toggle --uninstall
rm -- ~/.local/bin/wechat-toggle
```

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

脚本使用 `/usr/bin/python3` 和系统 PyGObject；开发环境另装 GTK 3 类型声明。测试使用内存设置和模拟窗口 / D-Bus，不修改桌面设置；实际窗口切换需在桌面验证。

## 许可证

[MIT](LICENSE-MIT) OR [Apache-2.0](LICENSE-APACHE) 双许可证，任选其一。
