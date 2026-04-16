#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
竞品口碑爬虫 - 消费金融/分期购物行业
目标平台：乐信、蚂蚁、京东金融、度小满
数据源：小红书、36氪、虎嗅
"""

import requests
from bs4 import BeautifulSoup
import json
import re
import os
import sys
from datetime import datetime, timedelta
from urllib.parse import quote, urlencode
import time
import random

# 导入代理池
from proxy_pool import ProxyPool, ProxyManager

# 竞品配置
COMPETITORS = {
    "乐信": ["乐信", "分期乐", "乐信集团"],
    "蚂蚁": ["蚂蚁借呗", "花呗", "蚂蚁集团", "支付宝借钱"],
    "京东金融": ["京东金融", "京东白条", "京东金条"],
    "度小满": ["度小满", "度小满金融", "有钱花"]
}

# 数据源配置
SOURCES = {
    "xiaohongshu": {
        "name": "小红书",
        "base_url": "https://www.xiaohongshu.com",
        "search_url": "https://www.xiaohongshu.com/search_result"
    },
    "36kr": {
        "name": "36氪",
        "base_url": "https://36kr.com",
        "search_url": "https://36kr.com/search/articles/"
    },
    "huxiu": {
        "name": "虎嗅",
        "base_url": "https://www.huxiu.com",
        "search_url": "https://www.huxiu.com/search"
    }
}

# 请求头池 - 随机轮换
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36 Edg/119.0.0.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:120.0) Gecko/20100101 Firefox/120.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Safari/605.1.15",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.0.0 Safari/537.36 OPR/104.0.0.0",
]

def get_headers():
    """获取随机请求头"""
    return {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1",
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "none",
        "Cache-Control": "max-age=0",
    }

class CompetitorCrawler:
    def __init__(self, data_dir="data", use_proxy=True):
        self.data_dir = data_dir
        self.use_proxy = use_proxy
        self.session = requests.Session()
        self.results = {comp: {"xiaohongshu": [], "36kr": [], "huxiu": []} for comp in COMPETITORS}
        
        # 初始化代理池
        if use_proxy:
            print("[爬虫] 初始化代理池...")
            self.proxy_pool = ProxyPool(enable_free=True)
            print(f"[爬虫] 代理池就绪，共 {self.proxy_pool.count()} 个代理")
        else:
            self.proxy_pool = None
        
        # 创建数据目录
        os.makedirs(data_dir, exist_ok=True)
        
        # 请求统计
        self.request_count = 0
        self.success_count = 0
    
    def _make_request(self, url, max_retries=3):
        """发起请求，支持代理轮换"""
        for attempt in range(max_retries):
            try:
                # 更新请求头
                headers = get_headers()
                
                # 获取代理
                proxy = None
                if self.use_proxy and self.proxy_pool:
                    proxy = self.proxy_pool.get_proxy()
                
                # 添加随机延迟
                delay = random.uniform(2, 5)
                time.sleep(delay)
                
                # 发起请求
                self.request_count += 1
                
                if proxy:
                    resp = self.session.get(url, headers=headers, proxies=proxy, timeout=15)
                else:
                    resp = self.session.get(url, headers=headers, timeout=15)
                
                if resp.status_code == 200:
                    self.success_count += 1
                    return resp
                elif resp.status_code == 403 or resp.status_code == 429:
                    # IP被封或限流，移除当前代理
                    if proxy and self.proxy_pool:
                        self.proxy_pool.remove_proxy(proxy)
                    print(f"  [警告] 状态码 {resp.status_code}，切换代理重试...")
                else:
                    print(f"  [警告] 状态码 {resp.status_code}")
                    
            except requests.exceptions.ProxyError as e:
                print(f"  [代理错误] {e}")
                if proxy and self.proxy_pool:
                    self.proxy_pool.remove_proxy(proxy)
            except requests.exceptions.Timeout:
                print(f"  [超时] 第 {attempt + 1} 次重试...")
            except Exception as e:
                print(f"  [请求错误] {e}")
        
        return None
    
    def crawl_xiaohongshu(self, keyword, competitor):
        """爬取小红书 - 使用搜索API模拟"""
        print(f"[小红书] 搜索: {keyword}")
        
        try:
            search_keyword = quote(keyword)
            url = f"https://www.xiaohongshu.com/search_result?keyword={search_keyword}"
            
            resp = self._make_request(url)
            if not resp:
                print(f"  [失败] 无法获取页面")
                return []
            
            soup = BeautifulSoup(resp.text, 'lxml')
            notes = []
            
            # 方式1: 从script标签中提取JSON数据
            scripts = soup.find_all('script')
            for script in scripts:
                if script.string and 'window.__INITIAL_STATE__' in script.string:
                    try:
                        json_str = re.search(r'window\.__INITIAL_STATE__\s*=\s*({.+?});', script.string)
                        if json_str:
                            data = json.loads(json_str.group(1))
                            if 'search' in data and 'notes' in data['search']:
                                for note in data['search']['notes'][:10]:
                                    notes.append({
                                        "title": note.get('title', ''),
                                        "content": note.get('desc', '')[:500],
                                        "author": note.get('user', {}).get('nickname', ''),
                                        "likes": note.get('likes', 0),
                                        "url": f"https://www.xiaohongshu.com/explore/{note.get('id', '')}",
                                        "date": note.get('time', ''),
                                        "source": "小红书"
                                    })
                    except Exception as e:
                        print(f"  [解析错误] {e}")
            
            # 方式2: 从页面结构中提取
            if not notes:
                cards = soup.select('[class*="note-item"], [class*="search-note"], .feeds-page > div')
                for card in cards[:10]:
                    try:
                        title_elem = card.select_one('.title, [class*="title"], h3, h4')
                        content_elem = card.select_one('.content, [class*="content"], .desc, p')
                        
                        title = title_elem.get_text(strip=True) if title_elem else ""
                        content = content_elem.get_text(strip=True)[:500] if content_elem else ""
                        
                        if title or content:
                            notes.append({
                                "title": title,
                                "content": content,
                                "author": "",
                                "likes": 0,
                                "url": url,
                                "date": "",
                                "source": "小红书"
                            })
                    except:
                        pass
            
            print(f"  [成功] 获取 {len(notes)} 条笔记")
            return notes
            
        except Exception as e:
            print(f"  [错误] {e}")
            return []
    
    def crawl_36kr(self, keyword, competitor):
        """爬取36氪文章"""
        print(f"[36氪] 搜索: {keyword}")
        
        try:
            search_keyword = quote(keyword)
            url = f"https://36kr.com/search/articles/{search_keyword}"
            
            resp = self._make_request(url)
            if not resp:
                print(f"  [失败] 无法获取页面")
                return []
            
            soup = BeautifulSoup(resp.text, 'lxml')
            articles = []
            
            # 查找文章列表
            article_items = soup.select('.article-item, .kr-flow-article-item, [class*="article"]')
            
            for item in article_items[:10]:
                try:
                    title_elem = item.select_one('.article-title, .title, h3, h4, a')
                    desc_elem = item.select_one('.article-desc, .desc, .summary, p')
                    
                    title = title_elem.get_text(strip=True) if title_elem else ""
                    desc = desc_elem.get_text(strip=True)[:500] if desc_elem else ""
                    
                    link_elem = item.select_one('a[href]')
                    article_url = ""
                    if link_elem:
                        href = link_elem.get('href', '')
                        article_url = f"https://36kr.com{href}" if href.startswith('/') else href
                    
                    if title:
                        articles.append({
                            "title": title,
                            "content": desc,
                            "author": "",
                            "likes": 0,
                            "url": article_url or url,
                            "date": "",
                            "source": "36氪"
                        })
                except:
                    pass
            
            # 尝试从JSON数据中提取
            if not articles:
                scripts = soup.find_all('script')
                for script in scripts:
                    if script.string and ('article' in script.string.lower() or 'search' in script.string.lower()):
                        try:
                            json_matches = re.findall(r'"title":\s*"([^"]+)".*?"summary":\s*"([^"]*)"', script.string)
                            for match in json_matches[:10]:
                                articles.append({
                                    "title": match[0],
                                    "content": match[1][:500],
                                    "author": "",
                                    "likes": 0,
                                    "url": url,
                                    "date": "",
                                    "source": "36氪"
                                })
                        except:
                            pass
            
            print(f"  [成功] 获取 {len(articles)} 篇文章")
            return articles
            
        except Exception as e:
            print(f"  [错误] {e}")
            return []
    
    def crawl_huxiu(self, keyword, competitor):
        """爬取虎嗅文章"""
        print(f"[虎嗅] 搜索: {keyword}")
        
        try:
            search_keyword = quote(keyword)
            url = f"https://www.huxiu.com/search?keyword={search_keyword}"
            
            resp = self._make_request(url)
            if not resp:
                print(f"  [失败] 无法获取页面")
                return []
            
            soup = BeautifulSoup(resp.text, 'lxml')
            articles = []
            
            # 查找文章列表
            article_items = soup.select('.article-item, .article-wrap, [class*="article"], .search-item')
            
            for item in article_items[:10]:
                try:
                    title_elem = item.select_one('.article-title, .title, h3, h4, a')
                    desc_elem = item.select_one('.article-desc, .desc, .summary, p')
                    
                    title = title_elem.get_text(strip=True) if title_elem else ""
                    desc = desc_elem.get_text(strip=True)[:500] if desc_elem else ""
                    
                    link_elem = item.select_one('a[href]')
                    article_url = ""
                    if link_elem:
                        href = link_elem.get('href', '')
                        article_url = f"https://www.huxiu.com{href}" if href.startswith('/') else href
                    
                    if title:
                        articles.append({
                            "title": title,
                            "content": desc,
                            "author": "",
                            "likes": 0,
                            "url": article_url or url,
                            "date": "",
                            "source": "虎嗅"
                        })
                except:
                    pass
            
            print(f"  [成功] 获取 {len(articles)} 篇文章")
            return articles
            
        except Exception as e:
            print(f"  [错误] {e}")
            return []
    
    def analyze_sentiment(self, text):
        """简单的情感分析"""
        positive_words = ['好', '棒', '优秀', '推荐', '满意', '方便', '快', '低', '优惠', '划算', '值得信赖', '靠谱']
        negative_words = ['坑', '骗', '高', '贵', '难', '慢', '差', '糟', '投诉', '套路', '陷阱', '坑人', '暴力催收', '逾期']
        
        text = str(text)
        pos_count = sum(1 for w in positive_words if w in text)
        neg_count = sum(1 for w in negative_words if w in text)
        
        if pos_count > neg_count:
            return "positive", pos_count
        elif neg_count > pos_count:
            return "negative", neg_count
        else:
            return "neutral", 0
    
    def run(self):
        """执行爬虫任务"""
        print("=" * 60)
        print(f"竞品口碑爬虫启动 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"代理池: {'启用' if self.use_proxy else '禁用'}")
        print("=" * 60)
        
        for competitor, keywords in COMPETITORS.items():
            print(f"\n【{competitor}】")
            print("-" * 40)
            
            for keyword in keywords:
                # 小红书
                xhs_data = self.crawl_xiaohongshu(keyword, competitor)
                self.results[competitor]["xiaohongshu"].extend(xhs_data)
                
                # 36氪
                kr_data = self.crawl_36kr(keyword, competitor)
                self.results[competitor]["36kr"].extend(kr_data)
                
                # 虎嗅
                hx_data = self.crawl_huxiu(keyword, competitor)
                self.results[competitor]["huxiu"].extend(hx_data)
        
        # 保存原始数据
        self.save_data()
        
        # 输出统计
        print("\n" + "=" * 60)
        print("爬虫任务完成")
        print(f"总请求: {self.request_count}, 成功: {self.success_count}")
        if self.proxy_pool:
            print(f"剩余代理: {self.proxy_pool.count()}")
        print("=" * 60)
        
        return self.results
    
    def save_data(self):
        """保存爬取的数据"""
        date_str = datetime.now().strftime('%Y%m%d')
        filepath = os.path.join(self.data_dir, f"raw_data_{date_str}.json")
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(self.results, f, ensure_ascii=False, indent=2)
        
        print(f"\n[保存] 原始数据已保存: {filepath}")


if __name__ == "__main__":
    crawler = CompetitorCrawler(use_proxy=True)
    crawler.run()
