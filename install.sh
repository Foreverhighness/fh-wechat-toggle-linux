#!/bin/sh
# SPDX-License-Identifier: MIT OR Apache-2.0
set -eu

bind_shortcut=true
case "${1:-}" in
    -h|--help)
        cat <<'EOF'
用法：./install.sh [--no-shortcut | --shortcut '<Control><Alt>w' --executable PATH]

默认安装到 ~/.local/bin，并登记 GNOME 快捷键 Ctrl+Alt+W。
PREFIX=/absolute/path 可修改安装前缀；--no-shortcut 仅复制脚本。
请以桌面用户运行，不要使用 sudo。
EOF
        exit 0
        ;;
    --no-shortcut)
        bind_shortcut=false
        shift
        if [ "$#" -ne 0 ]; then
            printf '%s\n' '--no-shortcut 不能与其他参数一起使用。' >&2
            exit 2
        fi
        ;;
esac

if [ "$(id -u)" -eq 0 ]; then
    printf '%s\n' '请以桌面用户运行安装脚本，不要使用 sudo。' >&2
    exit 1
fi

prefix=${PREFIX:-"$HOME/.local"}
case "$prefix" in
    /*) ;;
    *) printf '%s\n' 'PREFIX 必须是绝对路径。' >&2; exit 2 ;;
esac

/usr/bin/python3 - <<'PY'
import sys

if sys.version_info < (3, 10):
    sys.exit("需要 Python 3.10 或更新版本。")
try:
    import gi
    from gi.repository import Gio, GLib
    from Xlib import display
except ImportError as exc:
    sys.exit(f"缺少运行依赖：{exc}。请先按 README 安装系统依赖。")
PY

source_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
target="$prefix/bin/wechat-toggle"
install -d -- "$prefix/bin"
install -m 755 -- "$source_dir/wechat-toggle" "$target"
printf '已安装：%s\n' "$target"

if [ "$bind_shortcut" = true ]; then
    "$target" --install "$@"
fi
