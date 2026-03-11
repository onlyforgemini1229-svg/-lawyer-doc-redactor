# -*- coding: utf-8 -*-
"""文档处理器基类"""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import List, Tuple
from dataclasses import dataclass

from redaction.engine import RedactionMatch


@dataclass
class ProcessResult:
    """处理结果"""
    success: bool
    input_path: Path
    output_path: Path
    matches: List[RedactionMatch]
    error_message: str = ""
    ocr_used: bool = False  # 是否使用了OCR
    ocr_pages: int = 0      # 使用OCR处理的页数


class BaseProcessor(ABC):
    """文档处理器基类"""

    def __init__(self):
        self.supported_extensions = []

    @abstractmethod
    def can_process(self, file_path: Path) -> bool:
        """检查是否支持处理该文件"""
        pass

    @abstractmethod
    def process(
        self,
        file_path: Path,
        output_path: Path,
        engine,
        enabled_rules: List[str]
    ) -> ProcessResult:
        """
        处理文件

        Args:
            file_path: 输入文件路径
            output_path: 输出文件路径
            engine: 脱敏引擎
            enabled_rules: 启用的规则列表

        Returns:
            处理结果
        """
        pass

    @abstractmethod
    def extract_text(self, file_path: Path) -> str:
        """提取文件中的文本"""
        pass

    def _prepare_output_path(self, input_path: Path, output_path: Path = None) -> Path:
        """准备输出路径"""
        if output_path is None:
            return input_path.parent / f"{input_path.stem}_redacted{input_path.suffix}"

        # 确保输出目录存在
        try:
            output_path.parent.mkdir(parents=True, exist_ok=True)
        except Exception as e:
            from utils.logger import logger
            logger.warning(f"无法创建输出目录 {output_path.parent}: {e}")

        return output_path


__all__ = ['BaseProcessor', 'ProcessResult']
