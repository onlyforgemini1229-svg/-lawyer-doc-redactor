@echo off
chcp 65001 >nul
echo ====================================
echo  法律文件脱敏工具 V1.3
echo ====================================
echo.
echo 正在启动程序...
echo.

:: 检查exe文件是否存在
if exist "法律文件脱敏工具.exe" (
    echo [OK] 找到程序文件
) else if exist "dist\法律文件脱敏工具.exe" (
    echo [OK] 找到程序文件（在dist目录）
    cd dist
) else (
    echo [错误] 未找到程序文件：法律文件脱敏工具.exe
    echo.
    pause
    exit /b 1
)

:: 运行程序
echo [OK] 正在启动...
echo.
start "" "法律文件脱敏工具.exe"

:: 等待3秒后退出
timeout /t 3 /nobreak >nul
exit