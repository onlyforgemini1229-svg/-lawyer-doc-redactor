# -*- coding: utf-8 -*-
"""案号/案件编号正则表达式模式 - 增强版（支持OCR脏数据）"""

import re

# 案号标准格式：（年份）法院代字 案件类型 序号 号
# 增强版：支持中间有空格、换行
# 示例：（2023）京01民终1234号、（ 2023 ）京 01 民 终 1234 号
CASE_NUMBER_PATTERN = re.compile(r'''
    [\s\(（]*               # 可能的前导空格和左括号
    20\d{2}                 # 年份 2000-2099
    \s*                     # 允许任意空格
    [\)）]                  # 右括号
    \s*                     # 允许任意空格
    [\u4e00-\u9fa5a-zA-Z0-9\-]+  # 法院代字（可能包含空格）
    \s*                     # 允许任意空格
    [\u4e00-\u9fa5a-zA-Z0-9\-]+  # 案件类型（可能包含空格）
    \s*                     # 允许任意空格
    \d{1,6}                 # 序号
    \s*                     # 允许任意空格
    号                      # "号"字
''', re.VERBOSE | re.UNICODE)

# 简化案号格式：年份+法院+类型+号（支持空格）
# 示例：2023京01民终1234号、2023 京 01 民 终 1234 号
CASE_NUMBER_SIMPLE_PATTERN = re.compile(r'''
    \b                      # 单词边界
    (19|20)\d{2}           # 年份 1900-2099
    \s*                    # 允许任意空格
    [\u4e00-\u9fa5a-zA-Z0-9\-]+  # 法院代字
    \s*                    # 允许任意空格
    [\u4e00-\u9fa5a-zA-Z0-9\-]+  # 案件类型
    \s*                    # 允许任意空格
    \d{1,6}                # 序号
    \s*                    # 允许任意空格
    号                     # "号"字
    \b                      # 单词边界
''', re.VERBOSE | re.UNICODE)

# 执行案号：第xx号（支持空格）
EXECUTION_CASE_PATTERN = re.compile(r'''
    第                      # "第"字
    \s*                    # 允许任意空格
    \d{1,6}                # 序号
    \s*                    # 允许任意空格
    号                      # "号"字
''', re.VERBOSE | re.UNICODE)

# 文书号：（年份）某某法字第xx号（支持空格）
DOCUMENT_NUMBER_PATTERN = re.compile(r'''
    [\s\(（]*               # 可能的前导空格和左括号
    \d{4}                  # 四位年份
    \s*                    # 允许任意空格
    [\)）]                 # 右括号
    \s*                    # 允许任意空格
    [\u4e00-\u9fa5a-zA-Z0-9\-]+  # 文书类型
    \s*                    # 允许任意空格
    第                      # "第"字
    \s*                    # 允许任意空格
    \d{1,6}                # 序号
    \s*                    # 允许任意空格
    号                      # "号"字
''', re.VERBOSE | re.UNICODE)

# 合同名称（书名号内容，支持空格和换行）
# 示例：《买卖合同》、《 借款 合同 》
CONTRACT_TITLE_PATTERN = re.compile(r'''
    《                      # 左书名号
    \s*                    # 允许任意空格
    [^》]+                 # 书名号内容（直到遇到》）
    \s*                    # 允许任意空格
    》                      # 右书名号
''', re.VERBOSE | re.UNICODE)


def find_case_numbers(text: str) -> list:
    """
    查找文本中的所有案号

    Args:
        text: 待处理的文本

    Returns:
        案号列表，包含 (匹配文本, 起始位置, 结束位置)
    """
    results = []
    patterns = [
        CASE_NUMBER_PATTERN,
        CASE_NUMBER_SIMPLE_PATTERN,
        DOCUMENT_NUMBER_PATTERN,
        CONTRACT_TITLE_PATTERN,
    ]

    for pattern in patterns:
        for match in pattern.finditer(text):
            matched_text = match.group().strip()  # 去除首尾空格
            results.append({
                'text': matched_text,
                'start': match.start(),
                'end': match.end(),
                'type': 'case_number'
            })

    # 按起始位置排序
    results.sort(key=lambda x: x['start'])
    return results
