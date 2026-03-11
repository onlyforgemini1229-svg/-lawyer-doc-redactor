#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
律师文件脱敏工具 - 程序入口

用于对法律文书进行脱敏处理，支持 Word 和 PDF 格式。
"""

import sys
from pathlib import Path

# 添加项目根目录到Python路径
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from utils.logger import setup_logger, logger
from gui.main_window import main


def init_app():
    """初始化应用程序"""
    # 设置日志 - 打包后使用用户目录下的日志文件夹
    if getattr(sys, 'frozen', False):
        # 打包后的环境，使用用户主目录
        log_dir = Path.home() / ".lawyer_redactor" / "logs"
    else:
        # 开发环境，使用项目目录
        log_dir = PROJECT_ROOT / "logs"
    setup_logger(log_dir=log_dir, console_output=True)

    logger.info("=" * 50)
    logger.info("律师文件脱敏工具启动")
    logger.info("=" * 50)


if __name__ == "__main__":
    init_app()
    main()
