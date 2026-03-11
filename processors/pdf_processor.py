# -*- coding: utf-8 -*-
"""PDF 文档处理器 - 仅支持有文本层的 PDF"""

from pathlib import Path
from typing import List
import fitz  # PyMuPDF

from processors.base_processor import BaseProcessor, ProcessResult
from redaction.engine import RedactionMatch, RedactionEngine
from utils.logger import logger


class PDFProcessor(BaseProcessor):
    """PDF 文档处理器 - 仅支持有文本层的 PDF"""

    def __init__(self):
        super().__init__()
        self.supported_extensions = ['.pdf']

    def can_process(self, file_path: Path) -> bool:
        """检查是否支持处理该文件"""
        return file_path.suffix.lower() in self.supported_extensions

    @staticmethod
    def is_scanned_pdf(file_path: Path, check_pages: int = 3, threshold: int = 50) -> bool:
        """
        检测 PDF 是否为扫描件/纯图片 PDF

        Args:
            file_path: PDF 文件路径
            check_pages: 检查前几页（默认3页）
            threshold: 判定阈值：平均每页少于该字符数则判定为扫描件

        Returns:
            True: 是扫描件/纯图片 PDF
            False: 是普通 PDF（有文本层）
        """
        try:
            doc = fitz.open(str(file_path))
            if doc.page_count == 0:
                doc.close()
                return False

            # 只检查前几页
            pages_to_check = min(check_pages, doc.page_count)
            total_text_len = 0

            for page_num in range(pages_to_check):
                page = doc[page_num]
                text = page.get_text()
                # 去除空白字符后计算长度
                total_text_len += len(text.strip())

            doc.close()

            # 计算平均每页字符数
            avg_text_per_page = total_text_len / pages_to_check

            # 判定标准：平均每页少于阈值字符，则判定为扫描件
            is_scanned = avg_text_per_page < threshold

            if is_scanned:
                logger.info(f"检测到扫描件: 前{pages_to_check}页平均文本量={avg_text_per_page:.1f}字符/页")
            else:
                logger.info(f"检测到普通PDF: 前{pages_to_check}页平均文本量={avg_text_per_page:.1f}字符/页")

            return is_scanned

        except Exception as e:
            logger.error(f"扫描件检测失败: {e}")
            # 检测失败时默认为普通PDF，避免误判
            return False

    def extract_text(self, file_path: Path) -> str:
        """提取 PDF 中的文本"""
        try:
            doc = fitz.open(str(file_path))
            text_parts = []

            for page in doc:
                text = page.get_text()
                text_parts.append(text)

            doc.close()
            return '\n'.join(text_parts)

        except Exception as e:
            logger.error(f"提取 PDF 文本失败: {e}")
            return ""

    def process(
        self,
        file_path: Path,
        output_path: Path,
        engine: RedactionEngine,
        enabled_rules: List[str]
    ) -> ProcessResult:
        """
        处理 PDF 文档（仅支持有文本层的 PDF）
        """
        doc = None
        try:
            logger.info(f"开始处理 PDF 文档: {file_path}")

            # 检查文件是否存在
            if not file_path.exists():
                error_msg = f"文件不存在: {file_path}"
                logger.error(error_msg)
                return ProcessResult(
                    success=False,
                    input_path=file_path,
                    output_path=output_path,
                    matches=[],
                    error_message=error_msg
                )

            # 打开 PDF
            doc = fitz.open(str(file_path))

            # 检查是否是有效的 PDF
            if doc.page_count == 0:
                error_msg = f"PDF 文件没有页面: {file_path}"
                logger.error(error_msg)
                doc.close()
                return ProcessResult(
                    success=False,
                    input_path=file_path,
                    output_path=output_path,
                    matches=[],
                    error_message=error_msg
                )

            logger.info(f"PDF 打开成功，共 {doc.page_count} 页")
            engine.reset()

            all_matches: List[RedactionMatch] = []
            scanned_pages = []

            # 逐页处理
            for page_num, page in enumerate(doc):
                try:
                    # 检测页面是否有文本
                    text = page.get_text()
                    text_len = len(text.strip())

                    # 如果文本极少，认为是纯图片页，记录并跳过
                    if text_len < 10:
                        scanned_pages.append(page_num + 1)
                        logger.warning(f"第 {page_num + 1} 页为纯图片，无法处理")
                        continue

                    # 处理普通文本页面
                    matches = self._process_page(page, page_num, engine, enabled_rules)
                    all_matches.extend(matches)

                except Exception as e:
                    logger.warning(f"第 {page_num + 1} 页处理失败: {e}，跳过该页")
                    continue

            # 如果有扫描页，记录到错误信息
            error_msg = None
            if scanned_pages:
                error_msg = f"以下页面为纯图片，无法处理: {', '.join(map(str, scanned_pages))}。请先使用 Adobe Acrobat 或其他软件进行 OCR 识别。"

            # 保存文档
            output_path = self._prepare_output_path(file_path, output_path)
            doc.save(str(output_path), garbage=3, deflate=True)
            doc.close()
            doc = None

            logger.info(f"PDF 文档处理完成: {output_path}")
            logger.info(f"共处理 {len(all_matches)} 个敏感信息")

            return ProcessResult(
                success=True,
                input_path=file_path,
                output_path=output_path,
                matches=all_matches,
                error_message=error_msg
            )

        except Exception as e:
            logger.error(f"处理 PDF 文档失败: {type(e).__name__}: {e}")

            # 确保文档被关闭
            if doc is not None:
                try:
                    doc.close()
                except:
                    pass

            return ProcessResult(
                success=False,
                input_path=file_path,
                output_path=output_path,
                matches=[],
                error_message=f"{type(e).__name__}: {str(e)}"
            )

    def _process_page(
        self,
        page,
        page_num: int,
        engine: RedactionEngine,
        enabled_rules: List[str]
    ) -> List[RedactionMatch]:
        """处理普通文本页面"""
        # 获取页面文本
        text = page.get_text()

        if not text.strip():
            return []

        # 脱敏处理
        redacted_text, matches = engine.redact_text(text, enabled_rules)

        # 在 PDF 上绘制黑色矩形覆盖敏感信息
        for match in matches:
            # 查找匹配文本在页面中的所有实例
            instances = page.search_for(match.text)

            for inst in instances:
                # 绘制黑色矩形覆盖
                self._draw_redaction(page, inst, match.replacement)

        return matches

    def _draw_redaction(self, page, rect, replacement: str = ""):
        """在页面上绘制遮盖矩形"""
        # 转换为 fitz.Rect
        if not isinstance(rect, fitz.Rect):
            rect = fitz.Rect(rect)

        # 稍微扩大矩形以确保完全覆盖
        expand = 2
        draw_rect = fitz.Rect(
            rect.x0 - expand,
            rect.y0 - expand,
            rect.x1 + expand,
            rect.y1 + expand
        )

        # 绘制黑色矩形
        try:
            # 新版本 PyMuPDF (1.23.0+)
            page.draw_rect(
                draw_rect,
                color=(0, 0, 0),
                fill=(0, 0, 0),
                fill_opacity=1
            )
        except TypeError:
            # 旧版本 PyMuPDF
            page.draw_rect(
                draw_rect,
                color=(0, 0, 0),
                fill=(0, 0, 0)
            )

        # 可选：添加替换文本
        if replacement and replacement != '[***]':
            try:
                page.insert_text(
                    (draw_rect.x0, draw_rect.y1 - 5),
                    replacement,
                    fontsize=10,
                    color=(1, 1, 1)
                )
            except:
                pass


__all__ = ['PDFProcessor']
