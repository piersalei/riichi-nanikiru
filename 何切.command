#!/bin/bash
cd "$(dirname "$0")" || exit 1

PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
for d in "$HOME"/.nvm/versions/node/*/bin; do
  [ -d "$d" ] && PATH="$d:$PATH"
done
export PATH

if ! command -v node >/dev/null 2>&1; then
  echo ""
  echo "这台电脑还没有装 Node.js。请到 https://nodejs.org 下载安装，再双击这个文件。"
  echo "也可以直接双击「何切.html」离线学习（暂不支持局域网同步）。"
  echo ""
  read -r -p "按回车键关闭窗口…" _
  exit 1
fi

exec node tools/desktop_server.mjs
