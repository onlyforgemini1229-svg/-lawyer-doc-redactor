# -*- coding: utf-8 -*-
"""脱敏引擎核心"""

from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from utils.logger import logger

from redaction.matchers.regex_matcher import RegexMatcher
from redaction.matchers.ner_matcher import NERMatcher
from redaction.rules.entity_rules import EntityRulesManager
from redaction.rules.pattern_rules import PatternRulesManager
from config.settings import RedactionConfig, REPLACEMENT_PATTERNS


@dataclass
class RedactionMatch:
    """脱敏匹配结果"""
    text: str
    start: int
    end: int
    match_type: str
    replacement: str
    alias_for: Optional[str] = None  # 如果是简称，存储对应的全称


class RedactionEngine:
    """脱敏引擎核心"""

    def __init__(self, config: Optional[RedactionConfig] = None):
        self.config = config or RedactionConfig()
        self.regex_matcher = RegexMatcher({})
        self.ner_matcher = NERMatcher({})
        self.entity_rules = EntityRulesManager()
        self.pattern_rules = PatternRulesManager()

    def redact_text(self, text: str, enabled_rules: Optional[List[str]] = None) -> Tuple[str, List[RedactionMatch]]:
        """
        对文本进行脱敏处理

        Args:
            text: 待处理的文本
            enabled_rules: 启用的规则列表（None则使用配置中的规则）

        Returns:
            (脱敏后的文本, 匹配列表)
        """
        if enabled_rules is None:
            enabled_rules = self.config.enabled_rules

        # 查找所有匹配项
        matches = self._find_all_matches(text, enabled_rules)

        # 过滤白名单
        matches = self._filter_whitelist(matches)

        # 合并重叠的匹配项
        matches = self._merge_overlaps(matches)

        # 生成替换文本
        for match in matches:
            match.replacement = self._get_replacement(match.match_type, match.text, match.alias_for)

        # 应用脱敏
        redacted_text = self._apply_redactions(text, matches)

        logger.info(f"脱敏完成: 处理了 {len(matches)} 个敏感信息")
        return redacted_text, matches

    def _find_all_matches(self, text: str, enabled_rules: List[str]) -> List[RedactionMatch]:
        """查找所有匹配项"""
        matches = []

        # 使用正则匹配器
        regex_types = ['case_number', 'id_card', 'credit_code', 'phone', 'email', 'bank_card', 'date', 'address', 'property_cert', 'law_firm']
        enabled_regex_rules = [r for r in enabled_rules if r in regex_types]

        if enabled_regex_rules:
            regex_matches = self.regex_matcher.find_matches(text, enabled_regex_rules)
            for m in regex_matches:
                matches.append(RedactionMatch(
                    text=m['text'],
                    start=m['start'],
                    end=m['end'],
                    match_type=m['type'],
                    replacement=''
                ))

        # 使用NER匹配器
        ner_types = ['name', 'company', 'address']
        enabled_ner_rules = [r for r in enabled_rules if r in ner_types]

        if enabled_ner_rules:
            ner_matches = self.ner_matcher.find_matches(text, enabled_ner_rules)
            for m in ner_matches:
                matches.append(RedactionMatch(
                    text=m['text'],
                    start=m['start'],
                    end=m['end'],
                    match_type=m['type'],
                    replacement='',
                    alias_for=m.get('alias_for')  # 保存简称对应的全称
                ))

        # 按起始位置排序
        matches.sort(key=lambda x: x.start)
        return matches

    def _filter_whitelist(self, matches: List[RedactionMatch]) -> List[RedactionMatch]:
        """过滤白名单中的匹配项"""
        return [m for m in matches if not self.config.is_whitelisted(m.text)]

    def _merge_overlaps(self, matches: List[RedactionMatch]) -> List[RedactionMatch]:
        """合并重叠的匹配项"""
        if not matches:
            return []

        merged = [matches[0]]

        for current in matches[1:]:
            last = merged[-1]
            # 检查是否重叠
            if current.start <= last.end:
                # 合并
                merged[-1] = RedactionMatch(
                    text=last.text,
                    start=last.start,
                    end=max(last.end, current.end),
                    match_type=last.match_type,
                    replacement=''
                )
            else:
                merged.append(current)

        return merged

    def _get_replacement(self, match_type: str, original_text: str, alias_for: str = None) -> str:
        """获取替换文本

        Args:
            match_type: 匹配类型
            original_text: 原始文本
            alias_for: 如果是简称，这里是对应的全称
        """
        # 实体类型（姓名、公司等）使用不同的替换标识
        if match_type in ['name', 'company', 'address']:
            return self.entity_rules.get_replacement(match_type, original_text, alias_for)

        # 模式类型使用统一替换
        return self.pattern_rules.get_replacement(match_type, original_text)

    def _apply_redactions(self, text: str, matches: List[RedactionMatch]) -> str:
        """应用脱敏替换"""
        if not matches:
            return text

        # 从后向前替换，避免位置偏移
        result = text
        for match in reversed(matches):
            result = result[:match.start] + match.replacement + result[match.end:]

        return result

    def reset(self):
        """重置引擎状态"""
        self.entity_rules.reset_all()
        logger.info("脱敏引擎已重置")

    def add_to_whitelist(self, text: str):
        """添加到白名单"""
        self.config.add_to_whitelist(text)

    def remove_from_whitelist(self, text: str):
        """从白名单移除"""
        self.config.remove_from_whitelist(text)

    def get_whitelist(self) -> List[str]:
        """获取白名单"""
        return self.config.whitelist.copy()


__all__ = ['RedactionEngine', 'RedactionMatch']
