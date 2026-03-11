# -*- coding: utf-8 -*-
"""联系方式正则表达式模式 - 增强版（支持OCR脏数据）"""

import re

# 手机号码（中国大陆，支持空格和分隔符）
MOBILE_PATTERN = re.compile(r'''
    (?<![0-9-])               # 前面不能是数字或横线
    (                          # 号码开始
        1[3-9]                # 1开头，第二位3-9
        [\s\-]*\d[\s\-]*      # 第3位（允许空格和横线）
        \d[\s\-]*             # 第4位
        \d[\s\-]*             # 第5位
        \d[\s\-]*             # 第6位
        \d[\s\-]*             # 第7位
        \d[\s\-]*             # 第8位
        \d[\s\-]*             # 第9位
        \d[\s\-]*             # 第10位
        \d                    # 第11位
    )
    (?![0-9-])                 # 后面不能是数字或横线
''', re.VERBOSE | re.UNICODE)

# 固定电话（带区号，支持空格和分隔符）
LANDLINE_WITH_AREA_PATTERN = re.compile(r'''
    (?<![0-9-])               # 前面不能是数字或横线
    (                          # 号码开始
        0\d{2,3}              # 区号 0XX 或 0XXX
        [\s\-－]*             # 可选分隔符（空格或横线）
        \d{3,4}               # 号码前3-4位
        [\s\-－]*             # 可选分隔符
        \d{4}                 # 号码后4位
    )
    (?![0-9-])                 # 后面不能是数字或横线
''', re.VERBOSE | re.UNICODE)

# 400/800等服务电话（支持空格和分隔符）
SERVICE_PHONE_PATTERN = re.compile(r'''
    (?<![0-9-])               # 前面不能是数字或横线
    (                          # 号码开始
        [48]00                # 400或800
        [\s\-－]*             # 可选分隔符
        \d{3}                 # 前3位数字
        [\s\-－]*             # 可选分隔符
        \d{4}                 # 后4位数字
    )
    (?![0-9-])                 # 后面不能是数字或横线
''', re.VERBOSE | re.UNICODE)

# 邮箱地址（支持空格）
EMAIL_PATTERN = re.compile(r'''
    \b                        # 单词边界
    [a-zA-Z0-9._%+\s*-]+     # 用户名（允许空格和横线）
    @                         # @符号
    [a-zA-Z0-9.\s*-]+         # 域名（允许空格和横线）
    \.                        # 点
    [a-zA-Z]{2,}              # 顶级域名
    \b                        # 单词边界
''', re.VERBOSE | re.UNICODE)

# 银行卡号（16-19位，支持空格分组）
BANK_CARD_PATTERN = re.compile(r'''
    (?<![0-9])                # 前面不能是数字
    (                          # 卡号开始
        \d{4}                 # 前4位
        [\s\-]*               # 可选分隔符
        \d{4}                 # 次4位
        [\s\-]*               # 可选分隔符
        \d{4}                 # 次4位
        [\s\-]*               # 可选分隔符
        \d{4,7}               # 最后4-7位
    )
    (?![0-9])                  # 后面不能是数字
''', re.VERBOSE | re.UNICODE)

# 日期格式（多种，支持空格）
# 示例：1951年11月12日、1951 年 11 月 12 日
DATE_PATTERN = re.compile(r'''
    (                          # 组1：年月日格式
        (19|20)\d{2}          # 年份
        \s*                   # 允许空格
        [年\-./]              # 分隔符
        \s*                   # 允许空格
        (0[1-9]|1[0-2]|[1-9]) # 月份
        \s*                   # 允许空格
        [月\-./]              # 分隔符
        \s*                   # 允许空格
        (0[1-9]|[12]\d|3[01]|[1-9]) # 日期
        \s*                   # 允许空格
        [日]?                  # 可选的"日"字
    )
    |                          # 或
    (                          # 组2：月日年格式
        (0[1-9]|1[0-2]|[1-9]) # 月份
        \s*                   # 允许空格
        [\-./月]              # 分隔符
        \s*                   # 允许空格
        (0[1-9]|[12]\d|3[01]|[1-9]) # 日期
        \s*                   # 允许空格
        [\-./日]              # 分隔符
        \s*                   # 允许空格
        (19|20)\d{2}          # 年份
    )
''', re.VERBOSE | re.UNICODE)

# 地址模糊提取（以关键词为锚点）
# 示例：住所地：深圳市福田区XX路XX号
ADDRESS_PATTERN = re.compile(r'''
    (?:住所地|经常居住地|现住址|地址|住址|居住地|所在地)  # 锚点关键词
    \s*                      # 允许空格
    [:：]?                    # 可选冒号
    \s*                      # 允许空格
    ([\u4e00-\u9fa50-9a-zA-Z\s\-#号楼室室区路街道乡镇村巷号]+)  # 地址内容
    (?=[，,。；;、\n]|$)      # 后面是标点或换行或结尾
''', re.VERBOSE | re.UNICODE)

# 房产证/权属证号
# 示例：深房地字第2023号、粤房地权证穗字第0001234号
PROPERTY_CERT_PATTERN = re.compile(r'''
    [\u4e00-\u9fa5]{1,5}      # 前缀（如：深房地字、粤房地权证）
    \s*                      # 允许空格
    第                        # "第"字
    \s*                      # 允许空格
    \d+                      # 数字序号
    \s*                      # 允许空格
    号                        # "号"字
''', re.VERBOSE | re.UNICODE)


def find_phone_numbers(text: str) -> list:
    """
    查找文本中的所有电话号码
    """
    results = []
    patterns = [
        (MOBILE_PATTERN, 'mobile'),
        (LANDLINE_WITH_AREA_PATTERN, 'landline'),
        (SERVICE_PHONE_PATTERN, 'service'),
    ]

    for pattern, phone_type in patterns:
        for match in pattern.finditer(text):
            # 清理匹配结果（去除多余空格）
            matched_text = re.sub(r'\s+', '', match.group())
            results.append({
                'text': matched_text,
                'start': match.start(),
                'end': match.end(),
                'type': phone_type
            })

    results.sort(key=lambda x: x['start'])
    return results


def find_emails(text: str) -> list:
    """查找文本中的所有邮箱地址"""
    results = []
    for match in EMAIL_PATTERN.finditer(text):
        # 清理匹配结果（去除多余空格）
        matched_text = re.sub(r'\s+', '', match.group())
        results.append({
            'text': matched_text,
            'start': match.start(),
            'end': match.end(),
            'type': 'email'
        })
    results.sort(key=lambda x: x['start'])
    return results


def find_bank_cards(text: str) -> list:
    """查找文本中的所有银行卡号"""
    results = []
    for match in BANK_CARD_PATTERN.finditer(text):
        # 清理匹配结果（去除多余空格）
        matched_text = re.sub(r'[\s\-]+', '', match.group())
        results.append({
            'text': matched_text,
            'start': match.start(),
            'end': match.end(),
            'type': 'bank_card'
        })
    results.sort(key=lambda x: x['start'])
    return results


def find_dates(text: str) -> list:
    """查找文本中的所有日期"""
    results = []
    for match in DATE_PATTERN.finditer(text):
        matched_text = match.group().strip()
        results.append({
            'text': matched_text,
            'start': match.start(),
            'end': match.end(),
            'type': 'date'
        })
    results.sort(key=lambda x: x['start'])
    return results


def find_addresses(text: str) -> list:
    """查找文本中的所有地址"""
    results = []
    for match in ADDRESS_PATTERN.finditer(text):
        if match.lastindex and match.lastindex >= 1:
            address = match.group(1).strip()
            # 限制地址长度（10-50个字符）
            if 10 <= len(address) <= 50:
                results.append({
                    'text': address,
                    'start': match.start(),
                    'end': match.end(),
                    'type': 'address'
                })
    results.sort(key=lambda x: x['start'])
    return results


def find_property_certs(text: str) -> list:
    """查找文本中的所有房产证号"""
    results = []
    for match in PROPERTY_CERT_PATTERN.finditer(text):
        matched_text = re.sub(r'\s+', '', match.group())
        results.append({
            'text': matched_text,
            'start': match.start(),
            'end': match.end(),
            'type': 'property_cert'
        })
    results.sort(key=lambda x: x['start'])
    return results
