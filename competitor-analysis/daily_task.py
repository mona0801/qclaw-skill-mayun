#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
竞品分析定时任务入口
被cron定时调用，执行爬取和报告生成
"""

import sys
import os
import shutil
from datetime import datetime

# 切换到工作目录
workspace_dir = r"C:\Users\monayang\.qclaw\workspace-agent-976e932a"
os.chdir(workspace_dir)

# 输出目录
OUTPUT_DIR = r"C:\Users\monayang\Desktop\Qclaw\竞品爬虫"

# 添加路径
sys.path.insert(0, os.path.join(workspace_dir, 'competitor-analysis'))
sys.path.insert(0, os.path.join(workspace_dir, 'competitor-analysis', 'spiders'))

from crawler import CompetitorCrawler
from report_generator import ReportGenerator

def ensure_output_dirs():
    """确保输出目录存在"""
    data_dir = os.path.join(OUTPUT_DIR, "data")
    reports_dir = os.path.join(OUTPUT_DIR, "reports")
    os.makedirs(data_dir, exist_ok=True)
    os.makedirs(reports_dir, exist_ok=True)
    return data_dir, reports_dir

def run_daily_analysis():
    """执行每日分析"""
    print("=" * 70)
    print("竞品口碑分析定时任务启动")
    print(f"输出目录: {OUTPUT_DIR}")
    print("=" * 70)
    
    # 确保输出目录存在
    data_dir, reports_dir = ensure_output_dirs()
    
    # 步骤1: 爬取数据（启用代理池）
    print("\n步骤1: 开始爬取数据...")
    crawler = CompetitorCrawler(data_dir=data_dir, use_proxy=True)
    crawler.run()
    
    # 步骤2: 生成报告
    print("\n步骤2: 生成分析报告...")
    generator = ReportGenerator(
        data_dir=data_dir,
        reports_dir=reports_dir
    )
    result = generator.generate_report()
    
    if result:
        # 复制报告到根目录方便查看
        date_str = datetime.now().strftime('%Y%m%d')
        report_filename = f"report_{date_str}.html"
        root_report = os.path.join(OUTPUT_DIR, report_filename)
        shutil.copy(result['html_path'], root_report)
        
        print("\n" + "=" * 70)
        print("分析完成!")
        print(f"HTML报告: {root_report}")
        print("=" * 70)
        
        # 输出摘要供cron任务捕获
        print("\n报告摘要:\n")
        print(result['summary'])
        print("=" * 70)
        
        return result['summary']
    else:
        print("\n报告生成失败")
        return None

if __name__ == "__main__":
    summary = run_daily_analysis()
    sys.exit(0 if summary else 1)
