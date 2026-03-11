# -*- coding: utf-8 -*-
"""文件工具模块"""

import os
from pathlib import Path
from typing import List, Optional


def ensure_dir(path: Path) -> Path:
    """确保目录存在"""
    path = Path(path)
    path.mkdir(parents=True, exist_ok=True)
    return path


def get_output_path(input_path: Path, output_dir: Optional[Path] = None, suffix: str = "_redacted") -> Path:
    """
    获取输出文件路径

    Args:
        input_path: 输入文件路径
        output_dir: 输出目录（None则与输入文件同目录）
        suffix: 输出文件后缀

    Returns:
        输出文件路径
    """
    input_path = Path(input_path)

    if output_dir:
        output_dir = Path(output_dir)
        ensure_dir(output_dir)
        return output_dir / f"{input_path.stem}{suffix}{input_path.suffix}"

    return input_path.parent / f"{input_path.stem}{suffix}{input_path.suffix}"


def get_files_by_extensions(directory: Path, extensions: List[str]) -> List[Path]:
    """
    获取目录下指定扩展名的所有文件

    Args:
        directory: 目录路径
        extensions: 扩展名列表（如 ['.docx', '.pdf']）

    Returns:
        文件路径列表
    """
    directory = Path(directory)
    files = []

    for ext in extensions:
        files.extend(directory.glob(f"*{ext}"))
        # 递归搜索子目录
        files.extend(directory.rglob(f"*{ext}"))

    return sorted(set(files))


def is_supported_file(file_path: Path, supported_extensions: List[str]) -> bool:
    """
    检查文件是否支持

    Args:
        file_path: 文件路径
        supported_extensions: 支持的扩展名列表

    Returns:
        是否支持
    """
    return Path(file_path).suffix.lower() in supported_extensions


def format_file_size(size_bytes: int) -> str:
    """格式化文件大小"""
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size_bytes < 1024.0:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.1f} TB"


__all__ = [
    'ensure_dir',
    'get_output_path',
    'get_files_by_extensions',
    'is_supported_file',
    'format_file_size'
]
