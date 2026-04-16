# 竞品口碑分析系统 - 部署完成

## 项目结构
```
competitor-analysis/
├── spiders/
│   ├── crawler.py          # 爬虫脚本（集成代理池）
│   ├── report_generator.py # 报告生成器
│   └── proxy_pool.py       # 代理池管理
├── data/                    # 爬取的数据
│   └── raw_data_YYYYMMDD.json
├── reports/                 # HTML报告
│   └── report_YYYYMMDD.html
├── run.py                   # 手动运行入口
└── daily_task.py           # 定时任务入口
```

## 功能说明

### 1. 爬虫模块 (crawler.py)
- **目标竞品**: 乐信、蚂蚁、京东金融、度小满
- **数据源**: 小红书、36氪、虎嗅
- **爬取内容**: 用户口碑相关内容
- **代理池**: 自动获取免费代理，失败自动切换

### 2. 代理池模块 (proxy_pool.py)
- 自动从免费源获取代理
- 自动验证代理可用性
- 请求失败自动移除失效代理
- 支持自定义代理

### 3. 报告生成器 (report_generator.py)
- 生成HTML格式的日报
- 包含情感分析（正面/负面/中性）
- 统计各平台提及数量
- 展示关键内容摘要

### 4. 定时任务
- **执行时间**: 每天17:00 (Asia/Shanghai)
- **任务ID**: 9f99d09e-ad4e-442c-b1b0-408df5a6e8cd
- **交付方式**: Webchat消息推送

## 使用方法

### 手动运行
```bash
python competitor-analysis/run.py
```

### 查看报告
打开 `competitor-analysis/reports/report_YYYYMMDD.html`

### 管理定时任务
```bash
# 查看所有任务
openclaw cron list

# 暂停任务
openclaw cron edit 9f99d09e-ad4e-442c-b1b0-408df5a6e8cd --enabled false

# 恢复任务
openclaw cron edit 9f99d09e-ad4e-442c-b1b0-408df5a6e8cd --enabled true

# 删除任务
openclaw cron remove 9f99d09e-ad4e-442c-b1b0-408df5a6e8cd
```

## 代理池配置

### 添加自定义代理
编辑 `spiders/proxy_pool.py` 中的 `DEFAULT_PROXIES`:
```python
DEFAULT_PROXIES = [
    {"http": "http://127.0.0.1:7890", "https": "http://127.0.0.1:7890"},
    {"http": "http://user:pass@ip:port", "https": "http://user:pass@ip:port"},
]
```

### 禁用代理池
```python
crawler = CompetitorCrawler(use_proxy=False)
```

## 注意事项

1. **反爬机制**: 目标网站可能有反爬限制，代理池可以提高成功率
2. **免费代理**: 免费代理不稳定，建议添加付费代理或自建代理池
3. **请求频率**: 已添加随机延迟（2-5秒），避免触发限流
4. **数据质量**: 小红书等平台需要登录或特殊处理才能获取完整内容

## 首次运行结果
- 2026-04-16 成功运行
- 获取到13条小红书数据
- 生成HTML报告: `reports/report_20260416.html`

## 更新日志

### 2026-04-16
- ✅ 添加代理池模块
- ✅ 集成User-Agent轮换
- ✅ 自动代理验证和切换
- ✅ 请求失败自动重试
