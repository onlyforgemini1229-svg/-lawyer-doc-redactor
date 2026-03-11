#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
打包脚本 - 将程序打包成exe
"""

import os
import sys
import subprocess
from pathlib import Path

def check_and_install_requirements():
    """检查并安装打包所需的依赖"""
    print("检查打包依赖...")

    # 检查PyInstaller
    try:
        import PyInstaller
        print("[OK] PyInstaller 已安装")
    except ImportError:
        print("安装 PyInstaller...")
        subprocess.run([sys.executable, "-m", "pip", "install", "pyinstaller"], check=True)

    # 检查UPX（可选的压缩工具）
    upx_path = Path("upx.exe")
    if upx_path.exists():
        print("[OK] UPX 压缩工具已找到")
    else:
        print("提示: 下载 UPX (upx.exe) 到当前目录可进一步减小体积")
        print("  下载地址: https://github.com/upx/upx/releases")

def build_exe():
    """构建exe"""
    print("\n开始打包exe...")

    # 打包命令
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--name=法律文件脱敏工具",
        "--onefile",  # 打包成单个exe
        "--noconsole",  # 不显示控制台
        "--clean",  # 清理临时文件
        "--strip",  # 移除调试信息
        "--optimize=2",  # Python优化级别
        "--exclude-module=tkinter",
        "--exclude-module=matplotlib",
        "--exclude-module=numpy",
        "--exclude-module=pandas",
        "--exclude-module=scipy",
        "--exclude-module=sklearn",
        "--exclude-module=pytest",
        "--exclude-module=unittest",
        "--exclude-module=doctest",
        "--exclude-module=test",
        "--exclude-module=tests",
        "--hidden-import=jieba",
        "--hidden-import=loguru",
        "--hidden-import=regex",
        "--add-data=config;config",
        "--icon=icon.ico" if Path("icon.ico").exists() else "--icon=NONE",
        "main.py"
    ]

    print("执行命令:", " ".join(cmd))
    result = subprocess.run(cmd)

    if result.returncode == 0:
        print("\n[OK] 打包成功！")
        exe_path = Path("dist") / "法律文件脱敏工具.exe"
        if exe_path.exists():
            size = exe_path.stat().st_size / (1024*1024)  # MB
            print(f"[OK] exe文件已生成: {exe_path}")
            print(f"[OK] 文件大小: {size:.1f} MB")

            # 复制到项目根目录
            target = Path("法律文件脱敏工具.exe")
            target.write_bytes(exe_path.read_bytes())
            print(f"[OK] 已复制到: {target}")
    else:
        print("\n[ERROR] 打包失败")
        sys.exit(1)

def create_bat_runner():
    """创建批处理文件"""
    bat_content = """@echo off
cd /d "%~dp0"
"法律文件脱敏工具.exe"
pause
"""
    Path("运行程序.bat").write_text(bat_content, encoding='gbk')
    print("[OK] 已创建运行脚本: 运行程序.bat")

def main():
    """主函数"""
    print("=" * 50)
    print("法律文件脱敏工具 - 打包程序")
    print("=" * 50)

    # 检查依赖
    check_and_install_requirements()

    # 构建exe
    build_exe()

    # 创建批处理文件
    create_bat_runner()

    print("\n" + "=" * 50)
    print("打包完成！")
    print("=" * 50)
    print("运行方式:")
    print("1. 双击: 法律文件脱敏工具.exe")
    print("2. 或双击: 运行程序.bat")
    print("\n如果遇到问题，请检查:")
    print("- 确保所有依赖已安装: pip install -r requirements.txt")
    print("- 下载UPX可进一步减小体积")

if __name__ == "__main__":
    main()
