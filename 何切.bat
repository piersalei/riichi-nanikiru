@echo off
chcp 65001 >nul
cd /d "%~dp0"
where node >nul 2>nul
if errorlevel 1 goto nonode
node toolsdesktop_server.mjs
if errorlevel 1 pause
exit /b 0

:nonode
echo.
echo 这台电脑还没有装 Node.js。请到 https://nodejs.org 下载安装，再双击这个文件。
echo 也可以直接双击「何切.html」离线学习（暂不支持局域网同步）。
echo.
pause
exit /b 1
