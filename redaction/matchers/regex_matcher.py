# -*- coding: utf-8 -*-
"""正则表达式匹配器"""

from typing import List, Dict, Any
from config.patterns.case_numbers import find_case_numbers
from config.patterns.id_cards import find_id_cards, find_credit_codes
from config.patterns.contacts import (
    find_phone_numbers,
    find_emails,
    find_bank_cards,
    find_dates,
    find_addresses,
    find_property_certs,
)
from config.patterns.law_firms import find_law_firms


class RegexMatcher:
    """正则表达式匹配器"""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self._setup_matchers()

    def _setup_matchers(self):
        """配置匹配器"""
        self.match_functions = {
            'case_number': find_case_numbers,
            'id_card': find_id_cards,
            'credit_code': find_credit_codes,
            'phone': find_phone_numbers,
            'email': find_emails,
            'bank_card': find_bank_cards,
            'date': find_dates,
            'address': find_addresses,
            'property_cert': find_property_certs,
            'law_firm': find_law_firms,
        }

    def find_matches(self, text: str, enabled_rules: List[str]) -> List[dict]:
        """
        查找所有匹配的敏感信息

        Args:
            text: 待处理的文本
            enabled_rules: 启用的规则列表

        Returns:
            匹配结果列表，每项包含 text, start, end, type
        """
        results = []

        for rule in enabled_rules:
            if rule in self.match_functions:
                matches = self.match_functions[rule](text)
                results.extend(matches)

        # 按起始位置排序
        results.sort(key=lambda x: x['start'])
        return results

    def find_case_numbers(self, text: str) -> List[dict]:
        """查找案号"""
        return find_case_numbers(text)

    def find_id_cards(self, text: str) -> List[dict]:
        """查找身份证号"""
        return find_id_cards(text)

    def find_credit_codes(self, text: str) -> List[dict]:
        """查找统一社会信用代码"""
        return find_credit_codes(text)

    def find_phone_numbers(self, text: str) -> List[dict]:
        """查找电话号码"""
        return find_phone_numbers(text)

    def find_emails(self, text: str) -> List[dict]:
        """查找邮箱"""
        return find_emails(text)

    def find_bank_cards(self, text: str) -> List[dict]:
        """查找银行卡号"""
        return find_bank_cards(text)

    def find_dates(self, text: str) -> List[dict]:
        """查找日期"""
        return find_dates(text)


__all__ = ['RegexMatcher']
