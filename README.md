# B站热榜爬虫与可视化（bili-hot-charts）

Python 课程期末项目：一键抓取 B站综合热门榜，自动生成四张中文统计图表。

## 功能

- 从 B站官方热门接口抓取榜单数据（标题、分区、播放量、点赞数等）
- 本地缓存数据 JSON，断网时也能用缓存继续演示
- 自动生成四张图表（存于 `output/` 目录）：
  1. `bili_hot_top10.png` — 播放量 TOP10 横向条形图
  2. `bili_hot_areas.png` — 上榜视频分区占比饼图
  3. `bili_hot_scatter.png` — 播放量 vs 点赞数散点图
  4. `bili_hot_overview.png` — 2×2 数据总览图
- 自动探测系统中文点字体，图表中文不乱码

## 快速开始

```bash
# 1. 创建虚拟环境并安装依赖（需 Python 3.10+）
python -m venv venv
venv\Scripts\python.exe -m pip install -r requirements.txt

# 2. 抓取并画图（联网）
venv\Scripts\python.exe main.py run

# 其他命令
venv\Scripts\python.exe main.py fetch   # 只抓数据并缓存
venv\Scripts\python.exe main.py show    # 用缓存画图（可离线）
venv\Scripts\python.exe tests\test_pure.py   # 跑单元测试
```

## 项目结构

```
bili-hot-charts/
├── main.py           # 命令行入口（fetch / show / run）
├── scraper.py        # 抓取 B站热门榜 API，解析与缓存
├── charts.py         # matplotlib 画图（四张图 + 中文字体探测）
├── tests/test_pure.py    # 不联网的纯逻辑单元测试
├── output/           # 运行生成的缓存与图表（已 gitignore）
├── requirements.txt
└── README.md
```

## 数据来源

B站官方热门榜接口：`https://api.bilibili.com/x/web-interface/popular`，
仅用于课程学习，一次请求最多取 50 条，请求间隔远低于限制。

## 常见问题

- **图表中文显示方框？** 程序会自动探测微软雅黑/黑体等系统字体；
  若系统精简字体缺失，可安装「微软雅黑」后重跑。
- **抓取失败？** 接口偶发不稳定时 `run` 会自动改用本地缓存出图；
  删除 `output/bili_hot_cache.json` 并联网后重试即可。

## AI 使用说明

本项目在课程允许的 AI 辅助范围内完成（投入约 8~16 小时）：

- **AI 参与**：项目结构与模块划分建议、代码初稿生成、绘图 API 用法参考、README 起草。
- **人工完成**：需求与选题确定、接口字段逐项核对与解析逻辑修正、
  中文乱码问题的定位与字体探测方案设计、缓存降级策略设计、
  单元测试用例设计、代码逐行审读与修改、真实数据下的反复运行验证。
- 所有运行结果均基于真实抓取的当日榜单数据，未经任何编造。
