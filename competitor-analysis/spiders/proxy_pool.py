#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
代理池管理模块
支持免费代理和自定义代理
"""

import requests
import json
import random
import time
from datetime import datetime, timedelta

class ProxyPool:
    """代理池管理器"""
    
    # 免费代理API源
    FREE_PROXY_APIS = [
        # 89免费代理
        "https://www.89ip.cn/tqdl.html?api=1&num=30&port=&address=&isp=",
        # 代理66 (需要解析页面)
        # 快代理 (需要认证)
    ]
    
    # 内置代理模板（用户可手动填写）
    DEFAULT_PROXIES = [
        # 格式: {"http": "http://ip:port", "https": "http://ip:port"}
        # 示例: {"http": "http://127.0.0.1:7890", "https": "http://127.0.0.1:7890"}
    ]
    
    def __init__(self, custom_proxies=None, enable_free=True):
        """
        初始化代理池
        :param custom_proxies: 自定义代理列表
        :param enable_free: 是否启用免费代理
        """
        self.proxies = []
        self.enable_free = enable_free
        self.last_update = None
        self.update_interval = 300  # 5分钟更新一次
        
        # 添加自定义代理
        if custom_proxies:
            self.proxies.extend(custom_proxies)
        
        # 添加默认代理
        if self.DEFAULT_PROXIES:
            self.proxies.extend(self.DEFAULT_PROXIES)
        
        # 初始化时获取免费代理
        if enable_free:
            self.update_free_proxies()
    
    def update_free_proxies(self):
        """从免费源获取代理"""
        print("[代理池] 正在获取免费代理...")
        
        free_proxies = []
        
        # 尝试89免费代理
        try:
            url = "https://www.89ip.cn/tqdl.html?api=1&num=30&port=&address=&isp="
            resp = requests.get(url, timeout=10, headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            })
            
            if resp.status_code == 200:
                # 解析返回的代理IP列表
                content = resp.text
                # 89ip返回格式: IP:PORT 每行一个
                lines = [line.strip() for line in content.split('\n') if line.strip()]
                for line in lines:
                    if ':' in line and not line.startswith('<'):
                        ip_port = line.strip()
                        proxy = {
                            "http": f"http://{ip_port}",
                            "https": f"http://{ip_port}"
                        }
                        free_proxies.append(proxy)
                
                print(f"[代理池] 从89ip获取 {len(free_proxies)} 个代理")
        except Exception as e:
            print(f"[代理池] 89ip获取失败: {e}")
        
        # 尝试其他免费源
        # 这里可以添加更多代理源
        
        # 验证代理可用性
        valid_proxies = []
        for proxy in free_proxies[:10]:  # 只验证前10个
            if self._test_proxy(proxy):
                valid_proxies.append(proxy)
        
        print(f"[代理池] 验证通过 {len(valid_proxies)} 个代理")
        
        # 合并到代理池
        self.proxies.extend(valid_proxies)
        self.last_update = datetime.now()
    
    def _test_proxy(self, proxy, timeout=5):
        """测试代理是否可用"""
        test_urls = [
            "http://httpbin.org/ip",
            "https://httpbin.org/ip"
        ]
        
        for url in test_urls:
            try:
                resp = requests.get(url, proxies=proxy, timeout=timeout)
                if resp.status_code == 200:
                    return True
            except:
                pass
        return False
    
    def get_proxy(self):
        """随机获取一个代理"""
        if not self.proxies:
            if self.enable_free:
                self.update_free_proxies()
            if not self.proxies:
                return None
        
        # 检查是否需要更新
        if self.enable_free and self.last_update:
            elapsed = (datetime.now() - self.last_update).total_seconds()
            if elapsed > self.update_interval:
                self.update_free_proxies()
        
        return random.choice(self.proxies)
    
    def remove_proxy(self, proxy):
        """移除失效代理"""
        if proxy in self.proxies:
            self.proxies.remove(proxy)
            print(f"[代理池] 移除失效代理: {proxy['http']}")
    
    def get_all_proxies(self):
        """获取所有代理"""
        return self.proxies
    
    def count(self):
        """获取代理数量"""
        return len(self.proxies)


class ProxyManager:
    """代理管理器 - 提供上下文管理"""
    
    def __init__(self, proxy_pool):
        self.proxy_pool = proxy_pool
        self.current_proxy = None
    
    def __enter__(self):
        self.current_proxy = self.proxy_pool.get_proxy()
        return self.current_proxy
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            # 发生异常，可能是代理失效
            if self.current_proxy:
                self.proxy_pool.remove_proxy(self.current_proxy)
        return False


if __name__ == "__main__":
    # 测试代理池
    pool = ProxyPool(enable_free=True)
    print(f"\n代理池总数: {pool.count()}")
    
    proxy = pool.get_proxy()
    if proxy:
        print(f"随机代理: {proxy}")
