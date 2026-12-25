@echo off
chcp 65001 >nul
cd /d "%~dp0"
where git >nul 2>nul
if errorlevel 1 goto nogit
git pull --ff-only
if errorlevel 1 goto failed
echo.
echo 更新好了。回到浏览器刷新页面就能看到新内容。
echo.
pause
exit /b 0

:nogit
echo.
echo 这台电脑还没有装 Git。请到 https://git-scm.com 下载安装，再双击这个文件。
echo.
pause
exit /b 1

:failed
echo.
echo 没有更新成功。多半是网络问题，过一会儿再试。学习进度不受影响。
echo.
pause
exit /b 1
