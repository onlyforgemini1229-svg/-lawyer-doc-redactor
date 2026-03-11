# -*- coding: utf-8 -*-
"""身份信息正则表达式模式 - 增强版（支持OCR脏数据）"""

import re

# 18位身份证号（支持中间有空格）
ID_CARD_18_PATTERN = re.compile(r'''
    (?<![0-9])              # 前面不能是数字
    [1-9]                   # 首位1-9
    \s*\d{5}\s*             # 地区码（允许空格）
    (19|20)\d{2}            # 年份 1900-2099
    \s*                     # 允许空格
    (0[1-9]|1[0-2])         # 月份 01-12
    \s*                     # 允许空格
    (0[1-9]|[12]\d|3[01])   # 日期 01-31
    \s*\d{3}\s*             # 顺序码（允许空格）
    [0-9Xx]                 # 校验码
    (?![0-9])               # 后面不能是数字
''', re.VERBOSE | re.UNICODE)

# 15位身份证号（旧版，支持空格）
ID_CARD_15_PATTERN = re.compile(r'''
    (?<![0-9])              # 前面不能是数字
    [1-9]                   # 首位1-9
    \s*\d{14}\s*            # 其余14位数字（允许空格）
    (?![0-9])               # 后面不能是数字
''', re.VERBOSE | re.UNICODE)

# 统一社会信用代码（18位，支持空格）
CREDIT_CODE_PATTERN = re.compile(r'''
    (?<![0-9A-HJ-NPQRTUWXY])  # 前面不能是相关字符
    [0-9A-HJ-NPQRTUWXY]{2}     # 登记管理部门代码
    \s*
    \d{6}                      # 机构类别代码
    \s*
    [0-9A-HJ-NPQRTUWXY]{9}     # 主体识别码
    \s*
    [0-9A-HJ-NPQRTUWXY]        # 校验码
    (?![0-9A-HJ-NPQRTUWXY])     # 后面不能是相关字符
''', re.VERBOSE | re.UNICODE)

# 护照号码（中国护照，G+14位数字或E+14位数字，支持空格）
PASSPORT_PATTERN = re.compile(r'''
    (?<![0-9])              # 前面不能是数字
    [GE]                    # G或E开头
    \s*\d{14}\s*            # 14位数字（允许空格）
    (?![0-9])               # 后面不能是数字
''', re.VERBOSE | re.UNICODE)

# 香港身份证格式：H+8位数字+括号校验码
# 示例：H123456(7)、H 123456 ( 7 )
HK_ID_PATTERN = re.compile(r'''
    (?<![0-9A-Z])          # 前面不能是数字或字母
    [Hh]                    # H开头
    \s*
    \d{8}                   # 8位数字
    \s*
    [\(\（]?                # 可选左括号
    \s*
    [A0-9]                  # 校验码（括号内的）
    \s*
    [\)\）]?                # 可选右括号
    (?![0-9A-Z])            # 后面不能是数字或字母
''', re.VERBOSE | re.UNICODE)

# 香港永久性居民身份证：H+6位数字+(括号校验码)
# 示例：H082656(3)
HK_ID_PERMANENT_PATTERN = re.compile(r'''
    (?<![0-9A-Z])          # 前面不能是数字或字母
    [Hh]                    # H开头
    \s*
    \d{6}                   # 6位数字
    \s*
    [\(\（]?                # 可选左括号
    \s*
    [A0-9]                  # 校验码（括号内的）
    \s*
    [\)\）]?                # 可选右括号
    (?![0-9A-Z])            # 后面不能是数字或字母
''', re.VERBOSE | re.UNICODE)

# 澳门身份证格式：1+7位数字或7位数字
# 示例：1234567(8)、1 1234567 ( 8 )
MACAU_ID_PATTERN = re.compile(r'''
    (?<![0-9])              # 前面不能是数字
    1?                      # 可选的1
    \s*
    \d{7}                   # 7位数字
    \s*
    [\(\（]?                # 可选左括号
    \s*
    \d{1}                   # 校验码（括号内的）
    \s*
    [\)\）]?                # 可选右括号
    (?![0-9])               # 后面不能是数字
''', re.VERBOSE | re.UNICODE)

# 港澳居民来往内地通行证（回乡证）
# 示例：H12345678、M12345678
HK_MACAU_PASS_PATTERN = re.compile(r'''
    (?<![0-9A-Z])          # 前面不能是数字或字母
    [HMhm]                  # H或M开头
    \s*\d{10}\s*            # 10位数字（允许空格）
    (?![0-9A-Z])            # 后面不能是数字或字母
''', re.VERBOSE | re.UNICODE)

# 台湾居民来往大陆通行证（台胞证）
# 8位数字或新版18位
TAIWAN_PASS_PATTERN = re.compile(r'''
    (?<![0-9])              # 前面不能是数字
    \s*\d{8}\s*             # 8位数字（允许空格）
    (?![0-9])               # 后面不能是数字
''', re.VERBOSE | re.UNICODE)

# 外国人永久居留身份证
FOREIGNER_RESIDENCE_PATTERN = re.compile(r'''
    (?<![0-9A-Z])          # 前面不能是数字或字母
    [A-Z]{3}                # 3位字母（国籍代码）
    \s*
    \d{12}                  # 12位数字
    \s*
    (?![0-9A-Z])            # 后面不能是数字或字母
''', re.VERBOSE | re.UNICODE)


def find_id_cards(text: str) -> list:
    """
    查找文本中的所有身份证号

    Returns:
        身份证号列表，包含 (匹配文本, 起始位置, 结束位置, 类型)
    """
    results = []
    patterns = [
        (ID_CARD_18_PATTERN, 'id_card_18'),
        (ID_CARD_15_PATTERN, 'id_card_15'),
        (HK_ID_PATTERN, 'hk_id'),
        (HK_ID_PERMANENT_PATTERN, 'hk_id_permanent'),
        (MACAU_ID_PATTERN, 'macau_id'),
        (HK_MACAU_PASS_PATTERN, 'hk_macau_pass'),
        (TAIWAN_PASS_PATTERN, 'taiwan_pass'),
        (PASSPORT_PATTERN, 'passport'),
        (FOREIGNER_RESIDENCE_PATTERN, 'foreigner_residence'),
    ]

    for pattern, id_type in patterns:
        for match in pattern.finditer(text):
            matched_text = match.group().strip()  # 去除首尾空格
            # 对于空格很多的匹配，去除中间多余空格
            cleaned_text = re.sub(r'\s+', '', matched_text)
            results.append({
                'text': matched_text,
                'start': match.start(),
                'end': match.end(),
                'type': id_type
            })

    results.sort(key=lambda x: x['start'])
    return results


def find_credit_codes(text: str) -> list:
    """
    查找文本中的所有统一社会信用代码
    """
    results = []
    for match in CREDIT_CODE_PATTERN.finditer(text):
        matched_text = match.group().strip()
        cleaned_text = re.sub(r'\s+', '', matched_text)
        results.append({
            'text': matched_text,
            'start': match.start(),
            'end': match.end(),
            'type': 'credit_code'
        })
    results.sort(key=lambda x: x['start'])
    return results
