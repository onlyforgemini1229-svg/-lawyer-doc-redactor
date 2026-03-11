# -*- coding: utf-8 -*-
"""中文NLP工具模块"""

import re
import jieba
import jieba.posseg as pseg
from typing import List, Tuple, Set
from config.settings import (
    COMMON_SURNAMES,
    COMPANY_KEYWORDS,
    COMPANY_SHORT_KEYWORDS,
    LEGAL_CONTEXT_KEYWORDS
)


# 初始化jieba
jieba.initialize()


class ChineseNER:
    """中文命名实体识别器"""

    def __init__(self):
        self.surnames: Set[str] = set(COMMON_SURNAMES)
        self.company_keywords: Set[str] = set(COMPANY_KEYWORDS)
        self.legal_contexts: Set[str] = set(LEGAL_CONTEXT_KEYWORDS)

        # 存储简称到全称的映射
        self.company_alias_map: dict = {}

        # 加载自定义词典（可选）
        self._load_custom_dict()

    def _load_custom_dict(self):
        """加载自定义词典"""
        # 这里可以加载用户自定义的词典文件
        pass

    def _extract_company_aliases(self, text: str):
        """
        提取公司简称映射

        识别模式：
        - XX公司（以下简称"xxx"）
        - XX公司(以下简称'xxx')
        - XX公司（下称"xxx"）
        - XX公司(下称'xxx')
        """
        self.company_alias_map.clear()

        # 匹配模式：公司全称 + （以下简称/下称 + 引号内的简称）
        patterns = [
            r'([\u4e00-\u9fa5a-zA-Z0-9（）()]{2,30}?公司[^\（(]{0,5})[（(][以]*下称[为为]*[""''\"]([\u4e00-\u9fa5a-zA-Z0-9]{2,15})[""''\"\')）)]',
            r'([\u4e00-\u9fa5a-zA-Z0-9（）()]{2,30}?公司)[（(][以]*下称[为为]*[""''\"]([\u4e00-\u9fa5a-zA-Z0-9]{2,15})[""''\"\')）)]',
        ]

        for pattern in patterns:
            for match in re.finditer(pattern, text):
                full_name = match.group(1).strip()
                alias = match.group(2).strip()

                # 验证全称确实是公司名称
                if self._is_valid_company(full_name):
                    self.company_alias_map[alias] = full_name
                    from utils.logger import logger
                    logger.info(f"识别到公司简称映射: {alias} -> {full_name}")

    def find_companies_with_aliases(self, text: str) -> List[dict]:
        """
        识别公司名称（包括简称），支持简称映射

        首先提取简称映射，然后进行识别
        """
        # 先提取简称映射
        self._extract_company_aliases(text)

        # 获取常规识别结果
        results = self.find_companies(text)

        # 额外检查：识别文本中出现的简称
        for alias, full_name in self.company_alias_map.items():
            # 查找简称在文本中的所有出现位置
            for match in re.finditer(re.escape(alias), text):
                # 检查这个位置是否已经被识别
                is_duplicate = False
                for r in results:
                    if not (match.end() <= r['start'] or match.start() >= r['end']):
                        is_duplicate = True
                        break

                if not is_duplicate:
                    results.append({
                        'text': alias,
                        'start': match.start(),
                        'end': match.end(),
                        'type': 'company',
                        'alias_for': full_name  # 标记这是全称的简称
                    })

        results.sort(key=lambda x: x['start'])
        return results

    def find_names(self, text: str) -> List[dict]:
        """
        识别中文姓名

        策略：
        1. jieba分词 + 词性标注（nr标签）
        2. 常见姓氏匹配
        3. 上下文模式识别（"原告xxx"、"被告xxx"）
        """
        results = []
        seen = set()

        # 方法1: jieba分词 + 词性标注
        words = pseg.cut(text)
        for word, flag in words:
            if flag == 'nr' and len(word) >= 2 and len(word) <= 4:
                # 进一步验证是否是姓名
                if self._is_valid_name(word):
                    # 查找在文本中的位置
                    for match in re.finditer(re.escape(word), text):
                        key = (match.start(), match.end())
                        if key not in seen:
                            seen.add(key)
                            results.append({
                                'text': word,
                                'start': match.start(),
                                'end': match.end(),
                                'type': 'name'
                            })

        # 方法2: 常见姓氏模式匹配
        for surname in self.surnames:
            # 姓氏后跟1-2个字
            pattern = re.compile(f'{surname}[\\u4e00-\\u9fa5]{{1,2}}\\b')
            for match in pattern.finditer(text):
                word = match.group()
                if self._is_valid_name(word):
                    key = (match.start(), match.end())
                    if key not in seen:
                        seen.add(key)
                        results.append({
                            'text': word,
                            'start': match.start(),
                            'end': match.end(),
                            'type': 'name'
                        })

        # 方法3: 上下文模式识别
        for context in self.legal_contexts:
            pattern = re.compile(f'{context}[：:、，,\\s]*([\\u4e00-\\u9fa5]{{2,4}})')
            for match in pattern.finditer(text):
                name = match.group(1)
                if self._is_valid_name(name):
                    # 只提取名字部分
                    name_start = text.find(name, match.start())
                    name_end = name_start + len(name)
                    key = (name_start, name_end)
                    if key not in seen:
                        seen.add(key)
                        results.append({
                            'text': name,
                            'start': name_start,
                            'end': name_end,
                            'type': 'name'
                        })

        results.sort(key=lambda x: x['start'])
        return results

    def _is_valid_name(self, text: str) -> bool:
        """验证是否是有效姓名"""
        if len(text) < 2 or len(text) > 4:
            return False
        # 必须全是汉字
        if not all('\u4e00' <= c <= '\u9fff' for c in text):
            return False
        # 不能包含公司关键词
        if any(kw in text for kw in self.company_keywords):
            return False
        return True

    def find_companies(self, text: str) -> List[dict]:
        """
        识别公司名称（包括简称）

        策略：
        1. 完整公司后缀匹配（如"有限公司"、"股份公司"）
        2. 简称关键词匹配（如"科技"、"股份"）
        3. 上下文模式识别（如"被申请人某某科技"）
        """
        results = []
        seen = set()  # 防止重复

        # 方法1: 完整后缀匹配
        for keyword in self.company_keywords:
            pattern = re.compile(
                f'([\\u4e00-\\u9fa5a-zA-Z0-9（）()]{{2,30}}{keyword}[\\u4e00-\\u9fa5a-zA-Z0-9（）()]{{0,5}})',
                re.UNICODE
            )
            for match in pattern.finditer(text):
                company = match.group()
                if self._is_valid_company(company):
                    key = (match.start(), match.end())
                    if key not in seen:
                        seen.add(key)
                        results.append({
                            'text': company,
                            'start': match.start(),
                            'end': match.end(),
                            'type': 'company'
                        })

        # 方法2: 简称关键词匹配
        short_keywords = set(COMPANY_SHORT_KEYWORDS)
        for keyword in short_keywords:
            pattern = re.compile(
                f'([\\u4e00-\\u9fa5]{{2,10}}{keyword})',
                re.UNICODE
            )
            for match in pattern.finditer(text):
                company = match.group()
                if self._is_valid_company_short(company):
                    key = (match.start(), match.end())
                    if key not in seen:
                        seen.add(key)
                        results.append({
                            'text': company,
                            'start': match.start(),
                            'end': match.end(),
                            'type': 'company'
                        })

        # 方法3: 上下文模式识别
        legal_entity_contexts = [
            '原告[：:]', '被告[：:]', '申请人[：:]',
            '被申请人[：:]', '上诉人[：:]', '被上诉人[：:]',
        ]
        for context in legal_entity_contexts:
            pattern = re.compile(
                f'{context}([\\u4e00-\\u9fa5a-zA-Z0-9（）()]{{2,20}})',
                re.UNICODE
            )
            for match in pattern.finditer(text):
                entity = match.group(1)
                if self._is_potential_company(entity):
                    entity_start = text.find(entity, match.start())
                    entity_end = entity_start + len(entity)
                    key = (entity_start, entity_end)
                    if key not in seen:
                        seen.add(key)
                        results.append({
                            'text': entity,
                            'start': entity_start,
                            'end': entity_end,
                            'type': 'company'
                        })

        results.sort(key=lambda x: x['start'])
        return results

    def _is_valid_company(self, text: str) -> bool:
        """验证是否是有效公司名称"""
        if not any(kw in text for kw in self.company_keywords):
            return False
        if len(text) < 3 or len(text) > 50:
            return False
        return True

    def _is_valid_company_short(self, text: str) -> bool:
        """验证是否是有效的公司简称"""
        # 检查是否包含简称关键词
        from config.settings import COMPANY_SHORT_KEYWORDS
        if not any(kw in text for kw in COMPANY_SHORT_KEYWORDS):
            return False
        # 不能已经包含完整公司后缀
        if any(kw in text for kw in ['公司', '有限公司', '股份公司']):
            return False
        # 长度合理
        if len(text) < 4 or len(text) > 20:
            return False
        return True

    def _is_potential_company(self, text: str) -> bool:
        """检查是否可能是公司/组织"""
        # 长度检查
        if len(text) < 3 or len(text) > 30:
            return False
        # 检查是否包含公司相关关键词
        from config.settings import COMPANY_SHORT_KEYWORDS
        all_keywords = self.company_keywords | set(COMPANY_SHORT_KEYWORDS)
        if any(kw in text for kw in all_keywords):
            return True
        # 至少有2个以上的常见公司名称字符
        company_chars = ['科技', '股份', '集团', '控股', '发展', '建设', '投资']
        return any(kw in text for kw in company_chars)

    def find_addresses(self, text: str) -> List[dict]:
        """
        识别地址信息

        地址特征：
        - 包含省市区县镇村路巷号等关键词
        - 包含数字（门牌号）
        """
        address_keywords = [
            '省', '市', '区', '县', '镇', '乡', '村',
            '路', '街', '巷', '道', '号', '栋', '单元', '室',
            '大厦', '广场', '中心', '花园', '小区'
        ]

        results = []

        # 构建地址匹配模式
        pattern_parts = []
        for kw in address_keywords:
            pattern_parts.append(f'[\\u4e00-\\u9fa5]*{kw}')

        # 尝试匹配连续的地址模式
        pattern = re.compile(
            f'([\\u4e00-\\u9fa5]{{1,10}}(?:{",".join(address_keywords)})[\\u4e00-\\u9fa50-9a-zA-Z（）()]{{1,50}})',
            re.UNICODE
        )

        for match in pattern.finditer(text):
            address = match.group()
            if self._is_valid_address(address):
                results.append({
                    'text': address,
                    'start': match.start(),
                    'end': match.end(),
                    'type': 'address'
                })

        results.sort(key=lambda x: x['start'])
        return results

    def _is_valid_address(self, text: str) -> bool:
        """验证是否是有效地址"""
        # 至少包含一个地址关键词
        address_keywords = ['省', '市', '区', '县', '镇', '村', '路', '街', '巷', '号']
        if not any(kw in text for kw in address_keywords):
            return False
        # 长度合理
        if len(text) < 5 or len(text) > 100:
            return False
        return True


__all__ = ['ChineseNER']
