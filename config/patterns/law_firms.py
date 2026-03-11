# -*- coding: utf-8 -*-
"""律师事务所名称正则表达式模式"""

import re

# 律师事务所名称模式
# 匹配以"律师事务所"结尾的字符串
# 示例：北京市金杜律师事务所、上海市方达（深圳）律师事务所、广东广大律师事务所
LAW_FIRM_PATTERN = re.compile(r'''
    (?<![事务所])               # 后面不能是"事务所"三个字（避免重复匹配）
    [\s（(]*                   # 可能的前导空格和左括号
    [\u4e00-\u9fa5\(\)（）]{2,25}  # 律所名称（2-25个汉字或括号）
    \s*                        # 允许空格
    律师事务所                  # "律师事务所"后缀
    [\s）)]*                   # 可能的尾随空格和右括号
''', re.VERBOSE | re.UNICODE)

# 分所模式（包含分所关键字）
LAW_FIRM_BRANCH_PATTERN = re.compile(r'''
    (?<![所])                   # 后面不能是"所"字
    [\s（(]*                   # 可能的前导空格和左括号
    [\u4e00-\u9fa5\(\)（）]{2,20}  # 律所名称
    \s*                        # 允许空格
    分所                        # "分所"后缀
    [\s）)]*                   # 可能的尾随空格和右括号
''', re.VERBOSE | re.UNICODE)


def find_law_firms(text: str) -> list:
    """
    查找文本中的所有律师事务所名称

    Args:
        text: 待处理的文本

    Returns:
        律师事务所名称列表，包含 (匹配文本, 起始位置, 结束位置)
    """
    results = []

    # 合并两个模式
    for match in LAW_FIRM_PATTERN.finditer(text):
        matched_text = match.group().strip()
        results.append({
            'text': matched_text,
            'start': match.start(),
            'end': match.end(),
            'type': 'law_firm'
        })

    for match in LAW_FIRM_BRANCH_PATTERN.finditer(text):
        matched_text = match.group().strip()
        results.append({
            'text': matched_text,
            'start': match.start(),
            'end': match.end(),
            'type': 'law_firm'
        })

    # 按起始位置排序
    results.sort(key=lambda x: x['start'])
    return results


__all__ = ['find_law_firms', 'LAW_FIRM_PATTERN']
