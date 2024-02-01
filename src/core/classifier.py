# -*- coding: utf-8 -*-
"""
文件分类器
基于规则的文件分类引擎
"""

import logging
from typing import Dict, List, Optional
from pathlib import Path
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass
class ClassificationRule:
    """分类规则"""
    name: str
    extensions: List[str] = field(default_factory=list)
    keywords: List[str] = field(default_factory=list)
    exclude_keywords: List[str] = field(default_factory=list)
    children: List['ClassificationRule'] = field(default_factory=list)
    
    def matches(self, filename: str, extension: str) -> bool:
        """检查文件是否匹配规则"""
        # 排除关键词
        for keyword in self.exclude_keywords:
            if keyword.lower() in filename.lower():
                return False
        
        # 检查扩展名
        if self.extensions and extension.lower() in [ext.lower() for ext in self.extensions]:
            return True
        
        # 检查关键词
        for keyword in self.keywords:
            if keyword.lower() in filename.lower():
                return True
        
        return False


@dataclass
class ClassifiedFile:
    """分类后的文件"""
    original_path: str
    filename: str
    extension: str
    category: str
    subcategory: Optional[str] = None
    rule_matched: str = ""


class FileClassifier:
    """
    文件分类器
    
    功能:
    - 加载分类规则
    - 根据规则分类文件
    - 支持多级分类
    """
    
    def __init__(self, rules: Dict):
        self.rules = rules
        self.logger = logging.getLogger(__name__)
        self._parse_rules()
    
    def _parse_rules(self):
        """解析规则"""
        self.classification_rules = []
        
        if 'rules' in self.rules:
            for rule_data in self.rules['rules']:
                rule = self._parse_rule(rule_data)
                self.classification_rules.append(rule)
    
    def _parse_rule(self, data: Dict) -> ClassificationRule:
        """解析单条规则"""
        rule = ClassificationRule(
            name=data.get('name', 'Uncategorized'),
            extensions=data.get('match', {}).get('extensions', []),
            keywords=data.get('match', {}).get('keywords', []),
            exclude_keywords=data.get('match', {}).get('exclude_keywords', []),
        )
        
        # 解析子规则
        if 'children' in data:
            for child_data in data['children']:
                child_rule = self._parse_rule(child_data)
                rule.children.append(child_rule)
        
        return rule
    
    def classify(self, files: List) -> List[ClassifiedFile]:
        """
        分类文件
        
        Args:
            files: FileInfo 列表
            
        Returns:
            List[ClassifiedFile]: 分类后的文件列表
        """
        self.logger.info(f"[分类] 开始分类 {len(files)} 个文件")
        
        classified = []
        unclassified = []
        
        for file_info in files:
            classified_file = self._classify_single(file_info)
            
            if classified_file.category:
                classified.append(classified_file)
            else:
                unclassified.append(classified_file)
        
        # 处理未分类文件
        for cf in unclassified:
            cf.category = "ManualReview_人工复核"
        
        self.logger.info(f"[分类] 完成: {len(classified)} 已分类, "
                        f"{len(unclassified)} 待复核")
        
        return classified + unclassified
    
    def _classify_single(self, file_info) -> ClassifiedFile:
        """分类单个文件"""
        filename = Path(file_info.path).name
        extension = file_info.extension
        
        # 遍历顶级规则
        for rule in self.classification_rules:
            result = self._match_rule(rule, filename, extension)
            
            if result:
                return ClassifiedFile(
                    original_path=file_info.path,
                    filename=filename,
                    extension=extension,
                    category=result['category'],
                    subcategory=result['subcategory'],
                    rule_matched=rule.name,
                )
        
        # 未匹配任何规则
        return ClassifiedFile(
            original_path=file_info.path,
            filename=filename,
            extension=extension,
            category="",
            rule_matched="",
        )
    
    def _match_rule(self, rule: ClassificationRule, 
                   filename: str, extension: str) -> Optional[Dict]:
        """匹配规则"""
        # 检查是否匹配当前规则
        if rule.matches(filename, extension):
            # 检查子规则
            for child in rule.children:
                if child.matches(filename, extension):
                    return {
                        'category': rule.name,
                        'subcategory': child.name,
                    }
            
            return {
                'category': rule.name,
                'subcategory': None,
            }
        
        return None
    
    def get_category_summary(self, classified_files: List[ClassifiedFile]) -> Dict:
        """获取分类摘要"""
        summary = {}
        
        for cf in classified_files:
            category = cf.category
            if category not in summary:
                summary[category] = {'count': 0, 'files': []}
            
            summary[category]['count'] += 1
            summary[category]['files'].append(cf.filename)
        
        return summary


# 导出
__all__ = ['FileClassifier', 'ClassificationRule', 'ClassifiedFile']
