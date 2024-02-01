# -*- coding: utf-8 -*-
"""
文件扫描器
深度扫描目录，生成文件报告
"""

import os
import hashlib
import logging
from pathlib import Path
from typing import Dict, List, Optional
from dataclasses import dataclass
from datetime import datetime

logger = logging.getLogger(__name__)


@dataclass
class FileInfo:
    """文件信息"""
    path: str
    name: str
    extension: str
    size: int
    modified_time: datetime
    md5: Optional[str] = None


class FileScanner:
    """
    文件扫描器
    
    功能:
    - 递归扫描目录
    - 计算 MD5 哈希
    - 生成扫描报告
    """
    
    def __init__(self, calculate_md5: bool = True):
        self.calculate_md5 = calculate_md5
        self.logger = logging.getLogger(__name__)
        
        # 统计
        self.stats = {
            'total_files': 0,
            'total_size': 0,
            'by_extension': {},
            'errors': 0,
        }
    
    def scan(self, directory: str, 
             extensions: Optional[List[str]] = None,
             max_depth: Optional[int] = None) -> List[FileInfo]:
        """
        扫描目录
        
        Args:
            directory: 要扫描的目录
            extensions: 要扫描的扩展名列表 (如 ['.psd', '.ai'])
            max_depth: 最大递归深度
            
        Returns:
            List[FileInfo]: 文件信息列表
        """
        self.logger.info(f"[扫描] 开始扫描: {directory}")
        
        self._reset_stats()
        
        files = []
        base_path = Path(directory)
        
        try:
            files = self._scan_recursive(base_path, extensions, max_depth, 0)
        except Exception as e:
            self.logger.error(f"[扫描] 错误: {e}")
        
        self.logger.info(f"[扫描] 完成: {len(files)} 个文件, "
                        f"总大小: {self._format_size(self.stats['total_size'])}")
        
        return files
    
    def _scan_recursive(self, path: Path, extensions: Optional[List[str]],
                        max_depth: Optional[int], current_depth: int) -> List[FileInfo]:
        """递归扫描"""
        files = []
        
        if max_depth is not None and current_depth > max_depth:
            return files
        
        try:
            for item in path.iterdir():
                if item.is_file():
                    file_info = self._process_file(item, extensions)
                    if file_info:
                        files.append(file_info)
                        self._update_stats(file_info)
                        
                elif item.is_dir():
                    # 跳过隐藏目录和系统目录
                    if not item.name.startswith('.') and \
                       item.name not in ['__pycache__', 'node_modules']:
                        sub_files = self._scan_recursive(
                            item, extensions, max_depth, current_depth + 1
                        )
                        files.extend(sub_files)
                        
        except PermissionError:
            self.logger.warning(f"[扫描] 权限不足: {path}")
            self.stats['errors'] += 1
        except Exception as e:
            self.logger.warning(f"[扫描] 错误 {path}: {e}")
            self.stats['errors'] += 1
        
        return files
    
    def _process_file(self, path: Path, 
                      extensions: Optional[List[str]]) -> Optional[FileInfo]:
        """处理单个文件"""
        ext = path.suffix.lower()
        
        # 过滤扩展名
        if extensions and ext not in extensions:
            return None
        
        try:
            stat = path.stat()
            
            file_info = FileInfo(
                path=str(path),
                name=path.name,
                extension=ext,
                size=stat.st_size,
                modified_time=datetime.fromtimestamp(stat.st_mtime),
            )
            
            # 计算 MD5
            if self.calculate_md5 and stat.st_size < 100 * 1024 * 1024:  # < 100MB
                file_info.md5 = self._calculate_md5(path)
            
            return file_info
            
        except Exception as e:
            self.logger.warning(f"[文件] 处理失败 {path}: {e}")
            return None
    
    def _calculate_md5(self, path: Path) -> str:
        """计算 MD5 哈希"""
        md5 = hashlib.md5()
        
        try:
            with open(path, 'rb') as f:
                for chunk in iter(lambda: f.read(8192), b''):
                    md5.update(chunk)
            return md5.hexdigest()
        except Exception as e:
            self.logger.warning(f"[MD5] 计算失败 {path}: {e}")
            return ""
    
    def _update_stats(self, file_info: FileInfo):
        """更新统计"""
        self.stats['total_files'] += 1
        self.stats['total_size'] += file_info.size
        
        ext = file_info.extension or '(无扩展名)'
        if ext not in self.stats['by_extension']:
            self.stats['by_extension'][ext] = {'count': 0, 'size': 0}
        
        self.stats['by_extension'][ext]['count'] += 1
        self.stats['by_extension'][ext]['size'] += file_info.size
    
    def _reset_stats(self):
        """重置统计"""
        self.stats = {
            'total_files': 0,
            'total_size': 0,
            'by_extension': {},
            'errors': 0,
        }
    
    def _format_size(self, size: int) -> str:
        """格式化文件大小"""
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if size < 1024:
                return f"{size:.1f} {unit}"
            size /= 1024
        return f"{size:.1f} PB"
    
    def generate_report(self, files: List[FileInfo]) -> str:
        """生成扫描报告"""
        report = []
        report.append("=" * 60)
        report.append("DigitalAssetHub 文件扫描报告")
        report.append("=" * 60)
        report.append(f"扫描时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append(f"文件总数: {self.stats['total_files']}")
        report.append(f"总大小: {self._format_size(self.stats['total_size'])}")
        report.append("")
        
        report.append("按扩展名统计:")
        report.append("-" * 40)
        
        sorted_exts = sorted(
            self.stats['by_extension'].items(),
            key=lambda x: x[1]['count'],
            reverse=True
        )
        
        for ext, data in sorted_exts:
            report.append(f"  {ext:15} {data['count']:6} 个  {self._format_size(data['size'])}")
        
        if self.stats['errors'] > 0:
            report.append("")
            report.append(f"错误数: {self.stats['errors']}")
        
        report.append("=" * 60)
        
        return "\n".join(report)
    
    def save_report(self, files: List[FileInfo], output_path: str):
        """保存报告到文件"""
        report = self.generate_report(files)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(report)
        
        self.logger.info(f"[报告] 已保存到: {output_path}")


# 导出
__all__ = ['FileScanner', 'FileInfo']
