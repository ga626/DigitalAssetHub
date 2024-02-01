# -*- coding: utf-8 -*-
"""
DigitalAssetHub - 数字资产管理平台
主程序入口
"""

import os
import sys
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

# 设置工作目录
WORK_DIR = Path(__file__).parent.parent.absolute()
os.chdir(WORK_DIR)
sys.path.insert(0, str(WORK_DIR))

# 配置日志
def setup_logger():
    """配置日志"""
    log_dir = WORK_DIR / "logs"
    log_dir.mkdir(exist_ok=True)
    
    log_file = log_dir / f"organizer_{datetime.now().strftime('%Y%m%d')}.log"
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s [%(levelname)s] %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler(log_file, encoding='utf-8')
        ]
    )
    
    return logging.getLogger(__name__)

logger = setup_logger()


def main():
    """主函数"""
    logger.info("=" * 50)
    logger.info("DigitalAssetHub 数字资产管理平台 v2.0")
    logger.info("=" * 50)
    
    # 检查依赖
    _check_dependencies()
    
    # 创建GUI
    try:
        import tkinter as tk
        from tkinter import ttk, messagebox
    except ImportError:
        logger.error("tkinter 未安装")
        return 1
    
    root = tk.Tk()
    root.title("DigitalAssetHub - 数字资产管理平台 v2.0")
    root.geometry("1000x700")
    
    # 创建主界面
    from ui.main_window import MainWindow
    
    app = MainWindow(root)
    app.pack(fill=tk.BOTH, expand=True)
    
    logger.info("[主程序] UI初始化完成")
    
    # 运行应用
    root.mainloop()
    
    return 0


def _check_dependencies():
    """检查依赖"""
    logger.info("[依赖检查]")
    
    # 检查可选依赖
    try:
        from watchdog.observers import Observer
        logger.info("  [✓] watchdog (实时监控)")
    except ImportError:
        logger.info("  [-] watchdog (未安装，实时监控功能不可用)")
        logger.info("    安装: pip install watchdog")
    
    logger.info("[依赖检查] 完成\n")


def run_headless(source_dir: str, rules_file: str, output_dir: str):
    """
    无头模式运行（命令行）
    
    Args:
        source_dir: 源目录
        rules_file: 规则文件
        output_dir: 输出目录
    """
    from core.scanner import FileScanner
    from core.classifier import FileClassifier
    from core.organizer import FileOrganizer
    
    logger.info(f"[无头模式] 源目录: {source_dir}")
    logger.info(f"[无头模式] 规则文件: {rules_file}")
    logger.info(f"[无头模式] 输出目录: {output_dir}")
    
    # 扫描
    scanner = FileScanner()
    files = scanner.scan(source_dir)
    logger.info(f"[无头模式] 扫描完成，共 {len(files)} 个文件")
    
    # 加载规则
    with open(rules_file, 'r', encoding='utf-8') as f:
        rules = json.load(f)
    
    # 分类
    classifier = FileClassifier(rules)
    classified = classifier.classify(files)
    
    # 整理
    organizer = FileOrganizer(output_dir)
    result = organizer.organize(classified)
    
    logger.info(f"[无头模式] 整理完成")
    logger.info(f"  复制: {result['copied']} 个文件")
    logger.info(f"  跳过: {result['skipped']} 个文件")
    logger.info(f"  错误: {result['errors']} 个文件")


if __name__ == '__main__':
    if len(sys.argv) > 1:
        # 命令行模式
        import argparse
        
        parser = argparse.ArgumentParser(description='DigitalAssetHub')
        parser.add_argument('--source', required=True, help='源目录')
        parser.add_argument('--rules', required=True, help='规则文件')
        parser.add_argument('--output', required=True, help='输出目录')
        
        args = parser.parse_args()
        run_headless(args.source, args.rules, args.output)
    else:
        # GUI模式
        sys.exit(main())
