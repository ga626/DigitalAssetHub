# -*- coding: utf-8 -*-
"""
文件整理器
执行文件复制和整理操作
"""

import os
import shutil
import hashlib
import logging
from pathlib import Path
from typing import Dict, List, Set
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class OrganizeResult:
    """整理结果"""
    copied: int = 0
    skipped: int = 0
    errors: int = 0
    duplicates: int = 0
    total_size: int = 0


class FileOrganizer:
    """
    文件整理器
    
    功能:
    - 按分类组织文件
    - MD5 去重
    - 同名文件处理
    """
    
    def __init__(self, output_dir: str):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        self.logger = logging.getLogger(__name__)
        
        # 已复制的 MD5 记录
        self.md5_set: Set[str] = set()
        
        # 加载已存在的 MD5
        self._load_existing_md5()
        
        # 统计
        self.result = OrganizeResult()
    
    def _load_existing_md5(self):
        """加载已存在的 MD5"""
        md5_file = self.output_dir / ".organizer_md5.json"
        
        if md5_file.exists():
            try:
                import json
                with open(md5_file, 'r', encoding='utf-8') as f:
                    self.md5_set = set(json.load(f))
                self.logger.info(f"[去重] 已加载 {len(self.md5_set)} 个已有文件")
            except Exception as e:
                self.logger.warning(f"[去重] 加载失败: {e}")
    
    def _save_md5(self):
        """保存 MD5 记录"""
        md5_file = self.output_dir / ".organizer_md5.json"
        
        try:
            import json
            with open(md5_file, 'w', encoding='utf-8') as f:
                json.dump(list(self.md5_set), f, ensure_ascii=False)
        except Exception as e:
            self.logger.warning(f"[去重] 保存失败: {e}")
    
    def organize(self, classified_files: List) -> Dict:
        """
        整理文件
        
        Args:
            classified_files: ClassifiedFile 列表
            
        Returns:
            Dict: 整理结果统计
        """
        self.logger.info(f"[整理] 开始整理 {len(classified_files)} 个文件")
        
        # 重置统计
        self.result = OrganizeResult()
        
        for cf in classified_files:
            try:
                self._copy_file(cf)
            except Exception as e:
                self.logger.error(f"[整理] 复制失败 {cf.original_path}: {e}")
                self.result.errors += 1
        
        # 保存 MD5 记录
        self._save_md5()
        
        self.logger.info(f"[整理] 完成")
        self.logger.info(f"  复制: {self.result.copied}")
        self.logger.info(f"  跳过: {self.result.skipped}")
        self.logger.info(f"  重复: {self.result.duplicates}")
        self.logger.info(f"  错误: {self.result.errors}")
        self.logger.info(f"  总大小: {self._format_size(self.result.total_size)}")
        
        return {
            'copied': self.result.copied,
            'skipped': self.result.skipped,
            'duplicates': self.result.duplicates,
            'errors': self.result.errors,
            'total_size': self.result.total_size,
        }
    
    def _copy_file(self, classified_file):
        """复制单个文件"""
        source = Path(classified_file.original_path)
        
        # 目标目录
        if classified_file.subcategory:
            target_dir = self.output_dir / classified_file.category / classified_file.subcategory
        else:
            target_dir = self.output_dir / classified_file.category
        
        target_dir.mkdir(parents=True, exist_ok=True)
        
        # 计算 MD5
        md5 = self._calculate_md5(source)
        
        # 检查是否重复
        if md5 and md5 in self.md5_set:
            self.logger.debug(f"[跳过] 重复文件: {source.name}")
            self.result.skipped += 1
            self.result.duplicates += 1
            return
        
        # 目标文件路径
        target_path = target_dir / source.name
        
        # 处理同名文件
        if target_path.exists():
            target_path = self._get_unique_path(target_path)
        
        # 复制文件
        shutil.copy2(source, target_path)
        
        # 记录 MD5
        if md5:
            self.md5_set.add(md5)
        
        # 更新统计
        self.result.copied += 1
        self.result.total_size += source.stat().st_size
        
        self.logger.debug(f"[复制] {source.name} -> {target_path.relative_to(self.output_dir)}")
    
    def _calculate_md5(self, path: Path) -> str:
        """计算 MD5"""
        md5 = hashlib.md5()
        
        try:
            with open(path, 'rb') as f:
                for chunk in iter(lambda: f.read(8192), b''):
                    md5.update(chunk)
            return md5.hexdigest()
        except Exception as e:
            self.logger.warning(f"[MD5] 计算失败 {path}: {e}")
            return ""
    
    def _get_unique_path(self, path: Path) -> Path:
        """获取唯一的文件路径"""
        if not path.exists():
            return path
        
        # 文件名和扩展名
        name = path.stem
        ext = path.suffix
        parent = path.parent
        
        # 尝试添加数字后缀
        counter = 1
        while True:
            new_path = parent / f"{name}_{counter}{ext}"
            if not new_path.exists():
                return new_path
            counter += 1
    
    def _format_size(self, size: int) -> str:
        """格式化文件大小"""
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if size < 1024:
                return f"{size:.1f} {unit}"
            size /= 1024
        return f"{size:.1f} PB"
    
    def generate_report(self, classified_files: List) -> str:
        """生成整理报告"""
        summary = {}
        
        for cf in classified_files:
            category = cf.category
            if category not in summary:
                summary[category] = {'count': 0, 'files': []}
            summary[category]['count'] += 1
            summary[category]['files'].append(cf.filename)
        
        report = []
        report.append("=" * 60)
        report.append("DigitalAssetHub 文件整理报告")
        report.append("=" * 60)
        report.append(f"输出目录: {self.output_dir}")
        report.append("")
        
        report.append("分类统计:")
        report.append("-" * 40)
        
        for category, data in sorted(summary.items()):
            report.append(f"  {category}: {data['count']} 个文件")
        
        report.append("")
        report.append(f"整理结果:")
        report.append(f"  复制: {self.result.copied}")
        report.append(f"  跳过: {self.result.skipped}")
        report.append(f"  重复: {self.result.duplicates}")
        report.append(f"  错误: {self.result.errors}")
        report.append(f"  总大小: {self._format_size(self.result.total_size)}")
        
        report.append("=" * 60)
        
        return "\n".join(report)


# 导出
__all__ = ['FileOrganizer', 'OrganizeResult']
