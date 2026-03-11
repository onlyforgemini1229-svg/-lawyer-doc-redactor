# -*- coding: utf-8 -*-
"""命名实体识别匹配器"""

from typing import List, Dict, Any
from utils.chinese_nlp import ChineseNER


class NERMatcher:
    """命名实体识别匹配器"""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.ner = ChineseNER()

    def find_matches(self, text: str, enabled_rules: List[str]) -> List[dict]:
        """
        查找所有命名实体

        Args:
            text: 待处理的文本
            enabled_rules: 启用的规则列表

        Returns:
            匹配结果列表
        """
        results = []

        if 'name' in enabled_rules:
            results.extend(self.ner.find_names(text))

        if 'company' in enabled_rules:
            # 使用支持简称映射的方法
            results.extend(self.ner.find_companies_with_aliases(text))

        if 'address' in enabled_rules:
            results.extend(self.ner.find_addresses(text))

        # 按起始位置排序
        results.sort(key=lambda x: x['start'])
        return results

    def find_names(self, text: str) -> List[dict]:
        """查找姓名"""
        return self.ner.find_names(text)

    def find_companies(self, text: str) -> List[dict]:
        """查找公司名称（支持简称）"""
        return self.ner.find_companies_with_aliases(text)

    def find_addresses(self, text: str) -> List[dict]:
        """查找地址"""
        return self.ner.find_addresses(text)


__all__ = ['NERMatcher']
