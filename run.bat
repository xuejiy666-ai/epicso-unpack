@echo off
chcp 65001 >nul
cd /d "%~dp0"
where python >nul 2>nul || (echo 未检测到 python，请先安装 Python 3.8+ 并勾选 Add to PATH & pause & exit /b 1)
python epicso_unpack.py %*
if "%~1"=="" pause
