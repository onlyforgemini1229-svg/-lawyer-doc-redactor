# -*- coding: utf-8 -*-
"""全局配置设置"""

from typing import Dict, List


# 脱敏替换规则
REPLACEMENT_PATTERNS: Dict[str, str] = {
    'name': '[姓名]',
    'company': '[公司名称]',
    'case_number': '[案号]',
    'id_card': '[身份证号]',
    'credit_code': '[统一社会信用代码]',
    'phone': '[电话号码]',
    'address': '[地址]',
    'bank_card': '[银行卡号]',
    'date': '[日期]',
    'law_firm': '[律师事务所]',
}

# 支持的文件格式
SUPPORTED_WORD_FORMATS = ['.docx']
SUPPORTED_PDF_FORMATS = ['.pdf']
SUPPORTED_FORMATS = SUPPORTED_WORD_FORMATS + SUPPORTED_PDF_FORMATS

# 输出文件后缀
OUTPUT_SUFFIX = '_redacted'

# 常见中文姓氏（用于姓名识别）
COMMON_SURNAMES = [
    '王', '李', '张', '刘', '陈', '杨', '黄', '赵', '周', '吴',
    '徐', '孙', '马', '胡', '朱', '郭', '何', '罗', '高', '林',
    '顾', '梁', '宋', '郑', '谢', '韩', '唐', '冯', '于', '董',
    '萧', '程', '曹', '袁', '邓', '许', '傅', '沈', '曾', '彭',
    '吕', '苏', '卢', '蒋', '蔡', '贾', '丁', '魏', '薛', '叶',
    '阎', '余', '潘', '杜', '戴', '夏', '钟', '汪', '田', '任',
    '姜', '范', '方', '石', '姚', '谭', '廖', '邹', '熊', '金',
    '陆', '郝', '孔', '白', '崔', '康', '毛', '邱', '秦', '江',
    '史', '顾', '侯', '邵', '孟', '龙', '万', '段', '漕', '钱',
    '汤', '尹', '黎', '易', '常', '武', '乔', '贺', '赖', '龚',
]

# 公司名称关键词（完整后缀）
COMPANY_KEYWORDS = [
    '有限责任公司', '责任公司',
    '股份有限公司', '股份公司',
    '有限公司', '集团有限公司',
    '集团', '公司', '企业',
    '厂', '银行', '保险', '证券',
    '基金', '投资', '科技', '贸易',
    '实业', '发展', '建设', '控股',
    '分公司', '支行', '中心',
    '合作社', '工作室', '事务所',
    '商行', '商店', '商城', '广场',
    '医院', '学校', '研究院',
]

# 公司简称关键词（可能没有"公司"后缀）
COMPANY_SHORT_KEYWORDS = [
    '科技', '股份', '集团', '控股',
    '银行', '证券', '保险', '基金',
    '信托', '租赁', '拍卖', '担保',
    '咨询', '服务', '文化', '传媒',
    '网络', '信息', '系统', '技术',
    '电子', '软件', '数据', '智能',
]

# 法律文书上下文关键词
LEGAL_CONTEXT_KEYWORDS = [
    '原告', '被告', '申请人', '被申请人',
    '上诉人', '被上诉人', '第三人',
    '委托代理人', '法定代理人', '辩护人',
]

# 默认启用的脱敏规则
# 注意：law_firm（律师事务所名称）默认不启用，投标时需要保留律所名称
DEFAULT_ENABLED_RULES = [
    'name',
    'company',
    'case_number',
    'id_card',
    'credit_code',
    'phone',
    'bank_card',
]


class RedactionConfig:
    """脱敏配置类"""

    def __init__(self):
        self.enabled_rules: List[str] = DEFAULT_ENABLED_RULES.copy()
        self.whitelist: List[str] = []  # 白名单（不脱敏的词）
        self.custom_mappings: Dict[str, str] = {}  # 自定义映射

    def enable_rule(self, rule: str) -> None:
        """启用规则"""
        if rule not in self.enabled_rules:
            self.enabled_rules.append(rule)

    def disable_rule(self, rule: str) -> None:
        """禁用规则"""
        if rule in self.enabled_rules:
            self.enabled_rules.remove(rule)

    def add_to_whitelist(self, text: str) -> None:
        """添加到白名单"""
        if text not in self.whitelist:
            self.whitelist.append(text)

    def remove_from_whitelist(self, text: str) -> None:
        """从白名单移除"""
        if text in self.whitelist:
            self.whitelist.remove(text)

    def is_rule_enabled(self, rule: str) -> bool:
        """检查规则是否启用"""
        return rule in self.enabled_rules

    def is_whitelisted(self, text: str) -> bool:
        """检查是否在白名单中"""
        return text in self.whitelist
