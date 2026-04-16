#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
竞品口碑分析报告生成器
生成HTML格式的日报
"""

import json
import os
import sys
from datetime import datetime
from collections import defaultdict

class ReportGenerator:
    def __init__(self, data_dir="data", reports_dir="reports"):
        self.data_dir = data_dir
        self.reports_dir = reports_dir
        os.makedirs(reports_dir, exist_ok=True)
    
    def load_data(self, date_str=None):
        """加载指定日期的数据"""
        if date_str is None:
            date_str = datetime.now().strftime('%Y%m%d')
        
        filepath = os.path.join(self.data_dir, f"raw_data_{date_str}.json")
        
        if not os.path.exists(filepath):
            print(f"[错误] 数据文件不存在: {filepath}")
            return None
        
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def analyze_sentiment(self, text):
        """简单的情感分析"""
        positive_words = ['好', '棒', '优秀', '推荐', '满意', '方便', '快', '低', '优惠', '划算', '值得信赖', '靠谱', '良心', '透明', '安全']
        negative_words = ['坑', '骗', '高', '贵', '难', '慢', '差', '糟', '投诉', '套路', '陷阱', '坑人', '暴力催收', '逾期', '黑', '坑', '雷', '爆']
        
        text = str(text)
        pos_count = sum(1 for w in positive_words if w in text)
        neg_count = sum(1 for w in negative_words if w in text)
        
        if pos_count > neg_count:
            return "positive"
        elif neg_count > pos_count:
            return "negative"
        else:
            return "neutral"
    
    def generate_stats(self, data):
        """生成统计数据"""
        stats = {}
        
        for competitor, sources in data.items():
            total_items = 0
            sentiment_counts = {"positive": 0, "negative": 0, "neutral": 0}
            source_counts = {}
            
            for source, items in sources.items():
                source_counts[source] = len(items)
                total_items += len(items)
                
                for item in items:
                    text = f"{item.get('title', '')} {item.get('content', '')}"
                    sentiment = self.analyze_sentiment(text)
                    sentiment_counts[sentiment] += 1
            
            # 计算情感比例
            if total_items > 0:
                pos_rate = sentiment_counts["positive"] / total_items * 100
                neg_rate = sentiment_counts["negative"] / total_items * 100
                neu_rate = sentiment_counts["neutral"] / total_items * 100
            else:
                pos_rate = neg_rate = neu_rate = 0
            
            stats[competitor] = {
                "total": total_items,
                "sources": source_counts,
                "sentiment": sentiment_counts,
                "sentiment_rate": {
                    "positive": round(pos_rate, 1),
                    "negative": round(neg_rate, 1),
                    "neutral": round(neu_rate, 1)
                }
            }
        
        return stats
    
    def generate_html(self, data, date_str=None):
        """生成HTML报告"""
        if date_str is None:
            date_str = datetime.now().strftime('%Y%m%d')
        
        display_date = datetime.strptime(date_str, '%Y%m%d').strftime('%Y年%m月%d日')
        stats = self.generate_stats(data)
        
        html = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>竞品口碑日报 - {display_date}</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
            background: #f5f7fa;
            color: #333;
            line-height: 1.6;
        }}
        .container {{
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
        }}
        .header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 40px;
            border-radius: 12px;
            margin-bottom: 30px;
            box-shadow: 0 4px 20px rgba(0,0,0,0.1);
        }}
        .header h1 {{
            font-size: 32px;
            margin-bottom: 10px;
        }}
        .header .date {{
            font-size: 16px;
            opacity: 0.9;
        }}
        .summary-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }}
        .competitor-card {{
            background: white;
            border-radius: 12px;
            padding: 24px;
            box-shadow: 0 2px 12px rgba(0,0,0,0.08);
            transition: transform 0.2s;
        }}
        .competitor-card:hover {{
            transform: translateY(-4px);
            box-shadow: 0 8px 24px rgba(0,0,0,0.12);
        }}
        .competitor-name {{
            font-size: 20px;
            font-weight: 600;
            color: #333;
            margin-bottom: 16px;
            padding-bottom: 12px;
            border-bottom: 2px solid #f0f0f0;
        }}
        .stat-row {{
            display: flex;
            justify-content: space-between;
            margin-bottom: 12px;
            font-size: 14px;
        }}
        .stat-label {{
            color: #666;
        }}
        .stat-value {{
            font-weight: 600;
        }}
        .sentiment-bar {{
            display: flex;
            height: 8px;
            border-radius: 4px;
            overflow: hidden;
            margin-top: 8px;
        }}
        .sentiment-positive {{ background: #52c41a; }}
        .sentiment-negative {{ background: #ff4d4f; }}
        .sentiment-neutral {{ background: #d9d9d9; }}
        .sentiment-legend {{
            display: flex;
            gap: 16px;
            margin-top: 12px;
            font-size: 12px;
        }}
        .legend-item {{
            display: flex;
            align-items: center;
            gap: 6px;
        }}
        .legend-dot {{
            width: 8px;
            height: 8px;
            border-radius: 50%;
        }}
        .content-section {{
            background: white;
            border-radius: 12px;
            padding: 24px;
            margin-bottom: 20px;
            box-shadow: 0 2px 12px rgba(0,0,0,0.08);
        }}
        .section-title {{
            font-size: 18px;
            font-weight: 600;
            margin-bottom: 20px;
            padding-bottom: 12px;
            border-bottom: 2px solid #f0f0f0;
        }}
        .source-tabs {{
            display: flex;
            gap: 8px;
            margin-bottom: 20px;
            flex-wrap: wrap;
        }}
        .source-tab {{
            padding: 8px 16px;
            background: #f5f7fa;
            border-radius: 20px;
            font-size: 14px;
            cursor: pointer;
            transition: all 0.2s;
        }}
        .source-tab:hover {{
            background: #e6f7ff;
            color: #1890ff;
        }}
        .item-list {{
            display: flex;
            flex-direction: column;
            gap: 16px;
        }}
        .item-card {{
            padding: 16px;
            background: #fafafa;
            border-radius: 8px;
            border-left: 4px solid #1890ff;
        }}
        .item-title {{
            font-size: 15px;
            font-weight: 500;
            margin-bottom: 8px;
            color: #333;
        }}
        .item-content {{
            font-size: 14px;
            color: #666;
            line-height: 1.6;
            margin-bottom: 8px;
        }}
        .item-meta {{
            display: flex;
            gap: 16px;
            font-size: 12px;
            color: #999;
        }}
        .item-meta a {{
            color: #1890ff;
            text-decoration: none;
        }}
        .item-meta a:hover {{
            text-decoration: underline;
        }}
        .sentiment-tag {{
            display: inline-block;
            padding: 2px 8px;
            border-radius: 4px;
            font-size: 12px;
            font-weight: 500;
        }}
        .tag-positive {{
            background: #f6ffed;
            color: #52c41a;
        }}
        .tag-negative {{
            background: #fff2f0;
            color: #ff4d4f;
        }}
        .tag-neutral {{
            background: #f5f5f5;
            color: #999;
        }}
        .empty-state {{
            text-align: center;
            padding: 40px;
            color: #999;
        }}
        .footer {{
            text-align: center;
            padding: 20px;
            color: #999;
            font-size: 12px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>竞品口碑日报</h1>
            <div class="date">{display_date} | 消费金融/分期购物行业</div>
        </div>
        
        <div class="summary-grid">
'''
        
        # 生成竞品概览卡片
        for competitor, stat in stats.items():
            pos = stat['sentiment_rate']['positive']
            neg = stat['sentiment_rate']['negative']
            neu = stat['sentiment_rate']['neutral']
            
            html += f'''
            <div class="competitor-card">
                <div class="competitor-name">{competitor}</div>
                <div class="stat-row">
                    <span class="stat-label">总提及数</span>
                    <span class="stat-value">{stat['total']} 条</span>
                </div>
                <div class="stat-row">
                    <span class="stat-label">小红书</span>
                    <span class="stat-value">{stat['sources'].get('xiaohongshu', 0)} 条</span>
                </div>
                <div class="stat-row">
                    <span class="stat-label">36氪</span>
                    <span class="stat-value">{stat['sources'].get('36kr', 0)} 条</span>
                </div>
                <div class="stat-row">
                    <span class="stat-label">虎嗅</span>
                    <span class="stat-value">{stat['sources'].get('huxiu', 0)} 条</span>
                </div>
                <div class="sentiment-bar">
                    <div class="sentiment-positive" style="width: {pos}%"></div>
                    <div class="sentiment-neutral" style="width: {neu}%"></div>
                    <div class="sentiment-negative" style="width: {neg}%"></div>
                </div>
                <div class="sentiment-legend">
                    <div class="legend-item">
                        <div class="legend-dot" style="background: #52c41a;"></div>
                        <span>正面 {pos}%</span>
                    </div>
                    <div class="legend-item">
                        <div class="legend-dot" style="background: #d9d9d9;"></div>
                        <span>中性 {neu}%</span>
                    </div>
                    <div class="legend-item">
                        <div class="legend-dot" style="background: #ff4d4f;"></div>
                        <span>负面 {neg}%</span>
                    </div>
                </div>
            </div>
'''
        
        html += '''
        </div>
'''
        
        # 生成详细内容
        for competitor, sources in data.items():
            html += f'''
        <div class="content-section">
            <div class="section-title">{competitor}</div>
'''
            
            for source_name, items in sources.items():
                source_display = {"xiaohongshu": "小红书", "36kr": "36氪", "huxiu": "虎嗅"}.get(source_name, source_name)
                
                html += f'''
            <div style="margin-bottom: 24px;">
                <h4 style="margin-bottom: 12px; color: #666;">{source_display} ({len(items)} 条)</h4>
                <div class="item-list">
'''
                
                if items:
                    for item in items[:5]:  # 只显示前5条
                        text = f"{item.get('title', '')} {item.get('content', '')}"
                        sentiment = self.analyze_sentiment(text)
                        tag_class = f"tag-{sentiment}"
                        tag_text = {"positive": "正面", "negative": "负面", "neutral": "中性"}[sentiment]
                        
                        html += f'''
                    <div class="item-card">
                        <div class="item-title">{item.get('title', '无标题')}</div>
                        <div class="item-content">{item.get('content', '')[:200]}...</div>
                        <div class="item-meta">
                            <span class="sentiment-tag {tag_class}">{tag_text}</span>
                            <span>作者: {item.get('author', '匿名')}</span>
                            <span>点赞: {item.get('likes', 0)}</span>
                            <a href="{item.get('url', '#')}" target="_blank">查看原文</a>
                        </div>
                    </div>
'''
                else:
                    html += '''
                    <div class="empty-state">暂无数据</div>
'''
                
                html += '''
                </div>
            </div>
'''
            
            html += '''
        </div>
'''
        
        html += f'''
        <div class="footer">
            <p>竞品口碑分析系统 | 生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        </div>
    </div>
</body>
</html>
'''
        
        return html
    
    def generate_report(self, date_str=None):
        """生成完整报告"""
        if date_str is None:
            date_str = datetime.now().strftime('%Y%m%d')
        
        print(f"[报告生成] 日期: {date_str}")
        
        # 加载数据
        data = self.load_data(date_str)
        if data is None:
            return None
        
        # 生成HTML
        html = self.generate_html(data, date_str)
        
        # 保存文件
        filepath = os.path.join(self.reports_dir, f"report_{date_str}.html")
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(html)
        
        print(f"[报告生成] 已保存: {filepath}")
        
        # 同时生成文本摘要
        summary = self.generate_text_summary(data, date_str)
        
        return {
            "html_path": filepath,
            "summary": summary
        }
    
    def generate_text_summary(self, data, date_str):
        """生成文本摘要用于webchat展示"""
        display_date = datetime.strptime(date_str, '%Y%m%d').strftime('%Y年%m月%d日')
        stats = self.generate_stats(data)
        
        summary = f"竞品口碑日报 - {display_date}\n\n"
        
        for competitor, stat in stats.items():
            pos = stat['sentiment_rate']['positive']
            neg = stat['sentiment_rate']['negative']
            
            summary += f"{competitor}: {stat['total']}条提及"
            if stat['total'] > 0:
                summary += f" (正面{pos}% / 负面{neg}%)"
            summary += "\n"
            
            # 添加关键内容预览
            sources = data.get(competitor, {})
            all_items = []
            for source_items in sources.values():
                all_items.extend(source_items)
            
            # 找负面内容
            negative_items = []
            for item in all_items[:10]:
                text = f"{item.get('title', '')} {item.get('content', '')}"
                if self.analyze_sentiment(text)[0] == "negative":
                    negative_items.append(item.get('title', item.get('content', ''))[:50])
            
            if negative_items:
                summary += f"  [负面] {negative_items[0]}...\n"
        
        summary += f"\n完整报告: reports/report_{date_str}.html"
        
        return summary


if __name__ == "__main__":
    generator = ReportGenerator()
    result = generator.generate_report()
    if result:
        print("\n" + "=" * 60)
        print(result['summary'])
        print("=" * 60)
