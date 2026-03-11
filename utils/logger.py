# -*- coding: utf-8 -*-
"""日志工具模块"""

import sys
from pathlib import Path
from loguru import logger
from typing import Optional


def setup_logger(
    log_dir: Optional[Path] = None,
    log_level: str = "INFO",
    console_output: bool = True
) -> None:
    """
    配置日志系统

    Args:
        log_dir: 日志文件目录
        log_level: 日志级别
        console_output: 是否输出到控制台
    """
    # 移除默认处理器
    logger.remove()

    # 控制台输出 - 检查 stdout 是否可用
    if console_output and sys.stdout:
        logger.add(
            sys.stdout,
            format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <level>{message}</level>",
            level=log_level,
            colorize=True
        )

    # 文件输出 - 添加错误处理
    if log_dir:
        log_dir = Path(log_dir)
        try:
            log_dir.mkdir(parents=True, exist_ok=True)
            log_file = log_dir / "redactor_{time:YYYY-MM-DD}.log"

            logger.add(
                log_file,
                format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} | {message}",
                level=log_level,
                rotation="1 day",
                retention="30 days",
                encoding="utf-8"
            )
        except Exception as e:
            # 如果文件日志配置失败，只使用控制台输出
            logger.warning(f"无法创建日志文件: {e}")

    logger.info("日志系统初始化完成")


# 导出logger实例
__all__ = ['logger', 'setup_logger']
