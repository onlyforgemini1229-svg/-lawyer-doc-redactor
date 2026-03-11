# -*- coding: utf-8 -*-
"""模式脱敏规则"""

from typing import Dict, List


class PatternRule:
    """模式脱敏规则类"""

    def __init__(self, pattern_type: str, replacement_text: str):
        self.pattern_type = pattern_type
        self.replacement_text = replacement_text

    def get_replacement(self, original_text: str) -> str:
        """
        获取替换文本

        对于模式匹配（如身份证号、电话号），同一类型使用相同的替换文本
        """
        return self.replacement_text


class PatternRulesManager:
    """模式规则管理器"""

    def __init__(self):
        self.rules: Dict[str, PatternRule] = {}
        self._setup_default_rules()

    def _setup_default_rules(self):
        """设置默认规则"""
        default_rules = {
            'case_number': '[案号]',
            'id_card': '[身份证号]',
            'id_card_18': '[身份证号]',
            'id_card_15': '[身份证号]',
            'credit_code': '[统一社会信用代码]',
            'mobile': '[电话号码]',
            'landline': '[电话号码]',
            'service': '[电话号码]',
            'phone': '[电话号码]',
            'email': '[邮箱]',
            'bank_card': '[银行卡号]',
            'date': '[日期]',
            'passport': '[护照号]',
            'hk_macau_pass': '[港澳通行证]',
        }

        for pattern_type, replacement in default_rules.items():
            self.add_rule(pattern_type, replacement)

    def add_rule(self, pattern_type: str, replacement_text: str):
        """添加规则"""
        self.rules[pattern_type] = PatternRule(pattern_type, replacement_text)

    def get_rule(self, pattern_type: str) -> PatternRule:
        """获取规则"""
        return self.rules.get(pattern_type)

    def get_replacement(self, pattern_type: str, original_text: str = None) -> str:
        """获取替换文本"""
        rule = self.get_rule(pattern_type)
        if rule:
            return rule.get_replacement(original_text)
        return f'[{pattern_type}]'

    def has_rule(self, pattern_type: str) -> bool:
        """检查是否有对应规则"""
        return pattern_type in self.rules


__all__ = ['PatternRule', 'PatternRulesManager']
