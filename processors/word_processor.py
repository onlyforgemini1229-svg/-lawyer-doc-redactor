# -*- coding: utf-8 -*-
"""Word 文档处理器"""

from pathlib import Path
from typing import List
from docx import Document
from docx.shared import RGBColor

from processors.base_processor import BaseProcessor, ProcessResult
from redaction.engine import RedactionMatch, RedactionEngine
from utils.logger import logger


class WordProcessor(BaseProcessor):
    """Word 文档处理器"""

    def __init__(self):
        super().__init__()
        self.supported_extensions = ['.docx']

    def can_process(self, file_path: Path) -> bool:
        """检查是否支持处理该文件"""
        return file_path.suffix.lower() in self.supported_extensions

    def extract_text(self, file_path: Path) -> str:
        """提取 Word 文档中的文本"""
        try:
            doc = Document(file_path)
            text_parts = []

            # 提取段落文本
            for paragraph in doc.paragraphs:
                text_parts.append(paragraph.text)

            # 提取表格文本
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        text_parts.append(cell.text)

            return '\n'.join(text_parts)

        except Exception as e:
            logger.error(f"提取 Word 文本失败: {e}")
            return ""

    def process(
        self,
        file_path: Path,
        output_path: Path,
        engine: RedactionEngine,
        enabled_rules: List[str]
    ) -> ProcessResult:
        """
        处理 Word 文档

        策略：读取文档 -> 对每段文本脱敏 -> 重新构建文档
        """
        try:
            logger.info(f"开始处理 Word 文档: {file_path}")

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

            # 加载文档
            doc = Document(str(file_path))
            engine.reset()

            all_matches: List[RedactionMatch] = []

            # 处理段落
            for paragraph in doc.paragraphs:
                matches = self._process_paragraph(paragraph, engine, enabled_rules)
                all_matches.extend(matches)

            # 处理表格
            for table in doc.tables:
                matches = self._process_table(table, engine, enabled_rules)
                all_matches.extend(matches)

            # 处理页眉页脚
            for section in doc.sections:
                matches = self._process_header_footer(section.header, engine, enabled_rules)
                all_matches.extend(matches)
                matches = self._process_header_footer(section.footer, engine, enabled_rules)
                all_matches.extend(matches)

            # 保存文档
            output_path = self._prepare_output_path(file_path, output_path)
            doc.save(str(output_path))

            logger.info(f"Word 文档处理完成: {output_path}")
            logger.info(f"共处理 {len(all_matches)} 个敏感信息")

            return ProcessResult(
                success=True,
                input_path=file_path,
                output_path=output_path,
                matches=all_matches
            )

        except Exception as e:
            logger.error(f"处理 Word 文档失败: {type(e).__name__}: {e}")
            return ProcessResult(
                success=False,
                input_path=file_path,
                output_path=output_path,
                matches=[],
                error_message=f"{type(e).__name__}: {str(e)}"
            )

    def _process_paragraph(
        self,
        paragraph,
        engine: RedactionEngine,
        enabled_rules: List[str]
    ) -> List[RedactionMatch]:
        """处理段落 - 保留原始格式"""
        text = paragraph.text
        if not text.strip():
            return []

        # 脱敏处理
        redacted_text, matches = engine.redact_text(text, enabled_rules)

        # 如果有替换，更新段落（保留格式）
        if redacted_text != text:
            self._replace_text_keep_format(paragraph, text, redacted_text)

        return matches

    def _replace_text_keep_format(self, paragraph, old_text: str, new_text: str):
        """
        替换段落文本并保留原始格式

        策略：遍历所有 run，按位置匹配并替换，保留每个 run 的格式
        """
        # 如果文本完全相同，不处理
        if old_text == new_text:
            return

        # 收集所有 runs 的信息
        runs_info = []
        current_pos = 0

        for run in paragraph.runs:
            run_text = run.text
            if not run_text:
                runs_info.append({
                    'run': run,
                    'text': '',
                    'start': current_pos,
                    'format': self._get_run_format(run)
                })
                continue

            run_start = current_pos
            run_end = current_pos + len(run_text)
            runs_info.append({
                'run': run,
                'text': run_text,
                'start': run_start,
                'end': run_end,
                'format': self._get_run_format(run)
            })
            current_pos = run_end

        # 计算差异并应用替换
        self._apply_text_diff(paragraph, runs_info, old_text, new_text)

    def _get_run_format(self, run):
        """获取 run 的格式信息"""
        return {
            'bold': run.bold,
            'italic': run.italic,
            'underline': run.underline,
            'font_name': run.font.name,
            'font_size': run.font.size,
            'color': run.font.color.rgb if run.font.color and run.font.color.rgb else None,
        }

    def _apply_text_diff(self, paragraph, runs_info: list, old_text: str, new_text: str):
        """
        应用文本差异

        简化版本：清空并重新构建，尝试保留整体格式
        改进版本：逐字符匹配并保留格式
        """
        # 检测替换的位置
        import difflib
        matcher = difflib.SequenceMatcher(None, old_text, new_text)

        # 获取第一个 run 的基础格式（如果存在）
        base_format = None
        if runs_info:
            base_format = runs_info[0]['format']

        # 清空原有内容
        paragraph.clear()

        # 构建 new_text，在变化点使用不同格式
        last_end = 0
        current_run_format = base_format

        for tag, i1, i2, j1, j2 in matcher.get_opcodes():
            if tag == 'equal':
                # 相同部分，尝试保留原格式
                text = new_text[j1:j2]
                if text:
                    self._add_text_with_format(paragraph, text, current_run_format)
                last_end = j2
            elif tag == 'replace':
                # 替换部分，使用替换文本的格式（可以是红色标记）
                text = new_text[j1:j2]
                if text:
                    self._add_replaced_text(paragraph, text)
                last_end = j2
            elif tag == 'delete':
                # 删除部分
                last_end = j1
            elif tag == 'insert':
                # 插入部分
                text = new_text[j1:j2]
                if text:
                    self._add_replaced_text(paragraph, text)
                last_end = j2

    def _add_text_with_format(self, paragraph, text: str, format_info: dict):
        """添加带格式的文本"""
        if not text:
            return
        run = paragraph.add_run(text)
        if format_info:
            if format_info.get('bold') is not None:
                run.bold = format_info['bold']
            if format_info.get('italic') is not None:
                run.italic = format_info['italic']
            if format_info.get('underline') is not None:
                run.underline = format_info['underline']
            if format_info.get('font_name'):
                run.font.name = format_info['font_name']
            if format_info.get('font_size'):
                run.font.size = format_info['font_size']
            if format_info.get('color'):
                run.font.color.rgb = format_info['color']

    def _add_replaced_text(self, paragraph, text: str):
        """添加替换后的文本（可以用特殊样式标记）"""
        if not text:
            return
        run = paragraph.add_run(text)
        # 替换的文本可以使用特殊颜色标记（可选）
        # run.font.color.rgb = RGBColor(255, 0, 0)  # 红色
        # run.font.highlight_color = WD_COLOR.YELLOW  # 高亮

    def _process_table(
        self,
        table,
        engine: RedactionEngine,
        enabled_rules: List[str]
    ) -> List[RedactionMatch]:
        """处理表格"""
        all_matches = []

        for row in table.rows:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    matches = self._process_paragraph(paragraph, engine, enabled_rules)
                    all_matches.extend(matches)

        return all_matches

    def _process_header_footer(
        self,
        header_footer,
        engine: RedactionEngine,
        enabled_rules: List[str]
    ) -> List[RedactionMatch]:
        """处理页眉或页脚"""
        all_matches = []

        for paragraph in header_footer.paragraphs:
            matches = self._process_paragraph(paragraph, engine, enabled_rules)
            all_matches.extend(matches)

        return all_matches


__all__ = ['WordProcessor']
