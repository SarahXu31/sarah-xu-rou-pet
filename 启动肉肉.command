#!/bin/bash
# 双击此文件即可启动「肉肉」桌面宠物（会打开一个终端窗口，关闭终端即退出宠物）
cd "$(dirname "$0")"
if [ ! -d node_modules ]; then
  echo "首次运行，正在安装依赖（electron）……"
  npm install --no-audit --no-fund --cache /tmp/roupet-npm-cache
fi
echo "启动肉肉桌面宠物中…… 关闭此终端窗口即可退出宠物。"
exec ./node_modules/.bin/electron .
