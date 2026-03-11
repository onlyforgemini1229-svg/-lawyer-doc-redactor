# -*- coding: utf-8 -*-
"""实体脱敏规则 - 智能公司识别"""

import re
from typing import Dict, List, Optional, Set


class EntityRule:
    """实体脱敏规则基类"""

    def __init__(self, entity_type: str, replacement_template: str):
        self.entity_type = entity_type
        self.replacement_template = replacement_template
        self.counters: Dict[str, int] = {}
        # 存储原始文本到规范化文本的映射
        self.normalized_map: Dict[str, str] = {}
        # 存储规范化文本到替换文本的映射
        self.replacement_map: Dict[str, str] = {}

        # 公司名称专用：存储核心字号到替换ID的映射
        self.company_core_map: Dict[str, str] = {}  # 核心字号 -> 替换ID
        self.company_full_names: Dict[str, str] = {}  # 核心字号 -> 全称

    def normalize(self, text: str) -> str:
        """
        规范化实体文本，用于识别同一实体的不同形式
        """
        if self.entity_type == 'company':
            return self._normalize_company(text)
        elif self.entity_type == 'name':
            return self._normalize_name(text)
        else:
            return text.strip()

    def extract_company_core(self, company: str) -> Optional[str]:
        """
        提取公司核心字号

        例如：
        - "北京东华科技有限公司" -> "东华"
        - "上海未来网络科技有限公司" -> "未来网络"
        - "广东长城科技股份有限公司" -> "长城"
        """
        if self.entity_type != 'company':
            return None

        company = company.strip()

        # 去除括号内容
        company = re.sub(r'[（(][^）)]*[）)]', '', company)

        # 去除常见前缀（地名）
        prefixes = [
            '北京', '上海', '天津', '重庆', '广东', '江苏', '浙江', '四川',
            '湖北', '湖南', '河南', '河北', '山东', '山西', '陕西', '江西',
            '安徽', '福建', '云南', '贵州', '四川', '辽宁', '吉林', '黑龙江',
            '内蒙古', '广西', '西藏', '宁夏', '新疆', '海南', '香港', '澳门',
            '中国', '中华'
        ]

        # 尝试去除前缀
        for prefix in prefixes:
            if company.startswith(prefix):
                remaining = company[len(prefix):]
                # 如果剩余部分足够长，认为去除成功
                if len(remaining) >= 3:
                    company = remaining
                    break

        # 去除公司后缀
        suffixes = [
            '有限责任公司', '责任公司', '股份公司', '股份有限公司',
            '有限公司', '集团有限公司', '集团有限公司',
            '集团', '公司', '厂', '银行', '保险', '证券',
            '基金', '投资', '科技', '贸易', '实业',
            '发展', '建设', '控股', '企业', '分公司',
            '支行', '中心', '研究院', '学校'
        ]

        original = company
        for suffix in suffixes:
            if company.endswith(suffix):
                company = company[:-len(suffix)].strip()
                break

        # 提取核心字号（通常是2-6个字的主体）
        core = company

        # 如果太长，进一步简化（保留品牌部分）
        if len(core) > 8:
            # 尝试提取有意义的部分
            # 常见品牌词模式：XX科技、XX网络、XX实业等
            for keyword in ['科技', '网络', '实业', '数科', '信息', '系统', '技术', '数据', '智能', '电子', '软件']:
                if keyword in core:
                    core = core[:core.index(keyword) + len(keyword)]
                    break
            else:
                # 如果没有匹配，取前4-6个字
                core = core[:6]

        # 核心字号至少2个字
        if len(core) < 2:
            core = original[:4]

        return core

    def _normalize_company(self, company: str) -> str:
        """
        规范化公司名称 - 使用核心字号
        """
        core = self.extract_company_core(company)
        if core:
            return core
        return company.strip()

    def _normalize_name(self, name: str) -> str:
        """规范化姓名"""
        prefixes = ['先生', '女士', '同志']
        name = name.strip()
        for prefix in prefixes:
            if name.endswith(prefix):
                name = name[:-len(prefix)].strip()
        return name

    def get_replacement(self, original_text: str, alias_for: str = None) -> str:
        """
        获取替换文本 - 支持智能核心字号匹配

        Args:
            original_text: 原始文本
            alias_for: 如果是简称，这里是对应的全称
        """
        if self.entity_type == 'company':
            return self._get_company_replacement(original_text, alias_for)
        else:
            return self._get_default_replacement(original_text, alias_for)

    def _get_company_replacement(self, original_text: str, alias_for: str = None) -> str:
        """获取公司替换文本 - 智能匹配"""
        # 提取核心字号
        if alias_for:
            core = self.extract_company_core(alias_for)
        else:
            core = self.extract_company_core(original_text)

        if not core:
            return self._get_default_replacement(original_text, alias_for)

        # 检查是否已有该核心字号的替换
        if core in self.company_core_map:
            # 已存在，返回相同的替换ID
            return self.company_core_map[core]

        # 检查是否为通用词（防误伤）
        common_words = {'未来', '长城', '长江', '黄山', '泰山', '中华', '东方', '南方', '北方', '中央', '国际', '发展', '建设'}
        if core in common_words and len(alias_for or original_text) < 10:
            # 可能是通用词，不使用核心字号匹配
            return self._get_default_replacement(original_text, alias_for)

        # 为新的核心字号生成替换ID
        existing_count = len(self.company_core_map)
        if existing_count == 0:
            replacement = self.replacement_template
        else:
            base_name = self.replacement_template.strip('[]')
            replacement = f"[{base_name}{existing_count + 1}]"

        self.company_core_map[core] = replacement
        if alias_for:
            self.company_full_names[core] = alias_for

        return replacement

    def _get_default_replacement(self, original_text: str, alias_for: str = None) -> str:
        """默认替换逻辑"""
        text_to_normalize = alias_for if alias_for else original_text
        normalized = self.normalize(text_to_normalize)

        self.normalized_map[original_text] = normalized

        if normalized in self.replacement_map:
            return self.replacement_map[normalized]

        existing_count = len(self.replacement_map)
        if existing_count == 0:
            replacement = self.replacement_template
        else:
            base_name = self.replacement_template.strip('[]')
            replacement = f"[{base_name}{existing_count + 1}]"

        self.replacement_map[normalized] = replacement
        return replacement

    def check_core_match(self, text: str) -> Optional[str]:
        """
        检查文本是否匹配已知的公司核心字号

        返回匹配的替换ID，如果不匹配则返回None
        """
        if self.entity_type != 'company':
            return None

        for core, replacement in self.company_core_map.items():
            # 精确匹配核心字号
            if text == core:
                return replacement
            # 检查是否是核心字号的扩展（如核心是"东华"，文本是"东华数科"）
            if text.startswith(core) and len(text) <= len(core) + 4:
                # 进一步验证：检查是否包含行业关键词
                industry_keywords = ['科技', '股份', '集团', '控股', '网络', '信息', '数科', '技术', '电子']
                if any(kw in text for kw in industry_keywords):
                    return replacement

        return None

    def reset(self):
        """重置计数器"""
        self.counters.clear()
        self.normalized_map.clear()
        self.replacement_map.clear()
        self.company_core_map.clear()
        self.company_full_names.clear()


class EntityRulesManager:
    """实体规则管理器 - 智能公司识别"""

    def __init__(self):
        self.rules: Dict[str, EntityRule] = {}
        self._setup_default_rules()

    def _setup_default_rules(self):
        """设置默认规则"""
        default_rules = {
            'name': '[姓名]',
            'company': '[公司]',
            'address': '[地址]',
        }

        for entity_type, template in default_rules.items():
            self.add_rule(entity_type, template)

    def add_rule(self, entity_type: str, replacement_template: str):
        """添加规则"""
        self.rules[entity_type] = EntityRule(entity_type, replacement_template)

    def get_rule(self, entity_type: str) -> Optional[EntityRule]:
        """获取规则"""
        return self.rules.get(entity_type)

    def get_replacement(self, entity_type: str, original_text: str, alias_for: str = None) -> str:
        """获取替换文本"""
        rule = self.get_rule(entity_type)
        if rule:
            return rule.get_replacement(original_text, alias_for)
        return f'[{entity_type}]'

    def check_core_match(self, entity_type: str, text: str) -> Optional[str]:
        """检查文本是否匹配核心字号"""
        rule = self.get_rule(entity_type)
        if rule:
            return rule.check_core_match(text)
        return None

    def reset_all(self):
        """重置所有规则"""
        for rule in self.rules.values():
            rule.reset()


__all__ = ['EntityRule', 'EntityRulesManager']
