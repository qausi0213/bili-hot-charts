"""B站热榜可视化模块.

把 scraper 抓到的榜单数据画成四张中文图表：
1. 播放量 TOP10 横向条形图
2. 上榜视频分区占比饼图
3. 播放量-点赞数散点图
4. 2x2 总览图
"""

from __future__ import annotations

import os  # 设置环境变量
from collections import Counter  # 统计分区出现次数
from pathlib import Path

# matplotlib 的配置/字体缓存写到项目内目录，避免用户目录无写权限时报错
os.environ.setdefault("MPLCONFIGDIR", str(Path(__file__).parent / ".mplconfig"))

import matplotlib

matplotlib.use("Agg")  # 无窗口后台渲染，直接输出 PNG 文件

import matplotlib.pyplot as plt
from matplotlib import font_manager  # 用于注册系统字体

# 常见中文字体候选（Windows 优先微软雅黑）
_FONT_CANDIDATES = [
    ("Microsoft YaHei", "msyh.ttc"),
    ("SimHei", "simhei.ttf"),
    ("KaiTi", "simkai.ttf"),
    ("DengXian", "Deng.ttf"),
]


def setup_chinese_font() -> str:
    """探测系统中文字体并启用，返回实际使用的字体名."""
    for name, filename in _FONT_CANDIDATES:  # 逐个尝试候选字体
        for base in (Path("C:/Windows/Fonts"), Path("/usr/share/fonts")):  # Win 与 Linux 字体目录
            path = base / filename
            if path.exists():
                try:
                    font_manager.fontManager.addfont(str(path))  # 把字体文件注册进 matplotlib
                except Exception:
                    pass  # 注册失败不中断，继续尝试下一个
                plt.rcParams["font.family"] = ["sans-serif"]  # 全局启用该字体
                plt.rcParams["font.sans-serif"] = [name]
                plt.rcParams["axes.unicode_minus"] = False  # 防止负号显示成方块
                return name
    return "sans-serif"  # 都找不到就用默认字体（中文会变方块，但不报错）


def format_cn(num: float) -> str:
    """把数字格式化成中文习惯：万 / 亿."""
    num = float(num)
    if num >= 1e8:  # 上亿 → 保留 1 位小数
        return f"{num / 1e8:.1f}亿"
    if num >= 1e4:  # 上万 → 保留 1 位小数
        return f"{num / 1e4:.1f}万"
    return str(int(num))  # 万以内直接显示整数


def top_by(items: list[dict], key: str, n: int = 10) -> list[dict]:
    """按字段降序取前 n 条（纯函数，便于测试）."""
    return sorted(items, key=lambda x: x.get(key, 0), reverse=True)[:n]  # 降序排序后截取前 n 条


def _short_title(title: str, limit: int = 14) -> str:
    """超长标题截断，保证图表标签不溢出."""
    return title if len(title) <= limit else title[: limit - 1] + "…"  # 超长用省略号结尾


def _pie_colors(n: int) -> list:
    """从柔和的 Pastel1 调色板均匀取 n 种颜色；max(1, n-1) 防止除零."""
    return [plt.cm.Pastel1(i / max(1, n - 1)) for i in range(n)]


def _area_counts(items: list[dict], top_n: int = 8) -> tuple[list[str], list[int]]:
    """统计分区计数，返回（分区名列表, 对应数量列表），小分区合并为「其他」."""
    counts = Counter(x["area"] or "未知分区" for x in items)  # 分区为空归入「未知分区」
    areas = [a for a, _ in counts.most_common(top_n)]  # 出现次数最多的前 top_n 个分区
    values = [counts[a] for a in areas]
    rest = sum(counts.values()) - sum(values)  # 剩余小分区的总数
    if rest > 0:  # 有剩余才追加「其他」扇区
        areas.append("其他")
        values.append(rest)
    return areas, values


def plot_top_views(items: list[dict], path: str | Path, n: int = 10) -> Path:
    """播放量 TOP10 横向条形图."""
    top = top_by(items, "view", n)  # 第 1 步：按播放量取前 n 条
    # barh 自下而上绘制，reversed 后播放量最高的排在最上面
    titles = [_short_title(x["title"]) for x in reversed(top)]
    views = [x["view"] for x in reversed(top)]
    fig, ax = plt.subplots(figsize=(10, 6))  # 第 2 步：建 10x6 英寸画布
    bars = ax.barh(titles, views, color="#FB7299")  # B站粉
    ax.set_title(f"B站热榜播放量 TOP{n}")
    ax.set_xlabel("播放量")
    # 在每根条形右端标注格式化后的播放量（万/亿）
    for bar, v in zip(bars, reversed(views)):
        ax.text(
            bar.get_width(),  # 标注 x 位置：条形末端
            bar.get_y() + bar.get_height() / 2,  # 标注 y 位置：条形垂直中心
            f" {format_cn(v)}",
            va="center",
            fontsize=9,
        )
    fig.tight_layout()  # 自动收紧布局，防止标签被裁切
    fig.savefig(path, dpi=150)  # 保存为 150dpi 的 PNG
    plt.close(fig)  # 关闭画布释放内存
    return Path(path)


def plot_area_pie(items: list[dict], path: str | Path, top_n: int = 8) -> Path:
    """上榜视频分区占比饼图."""
    areas, values = _area_counts(items, top_n)  # 第 1 步：统计各分区数量
    fig, ax = plt.subplots(figsize=(8, 8))
    ax.pie(
        values,
        labels=areas,
        autopct="%1.1f%%",  # 每块显示百分比（1 位小数）
        startangle=90,  # 从 12 点方向开始绘制
        colors=_pie_colors(len(areas)),
    )
    ax.set_title(f"B站热榜分区分布（共 {len(items)} 条）")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return Path(path)


def plot_view_like_scatter(items: list[dict], path: str | Path) -> Path:
    """播放量与点赞数散点图."""
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.scatter(
        [x["view"] for x in items],
        [x["like"] for x in items],
        alpha=0.6,  # 半透明，点密集处也能看出叠加
        s=24,  # 点的大小
        c="#00AEEC",  # B站蓝
    )
    ax.set_title("播放量 vs 点赞数")
    ax.set_xlabel("播放量")
    ax.set_ylabel("点赞数")
    ax.ticklabel_format(style="plain", axis="both")  # 关闭科学计数法，显示完整数字
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return Path(path)


def plot_overview(items: list[dict], path: str | Path) -> Path:
    """2x2 总览图：TOP10 + 分区饼图 + 散点 + 数据摘要."""
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))  # 2 行 2 列四个子图
    fig.suptitle("B站热榜数据总览", fontsize=16, fontweight="bold")  # 整图大标题

    # 1) TOP10
    top = top_by(items, "view", 10)
    ax = axes[0, 0]
    ax.barh(
        [_short_title(x["title"]) for x in reversed(top)],
        [x["view"] for x in reversed(top)],
        color="#FB7299",
    )
    ax.set_title("播放量 TOP10")

    # 2) 分区饼图
    areas, values = _area_counts(items, 8)
    axes[0, 1].pie(
        values,
        labels=areas,
        autopct="%1.1f%%",
        startangle=90,
        colors=_pie_colors(len(areas)),
    )
    axes[0, 1].set_title("分区分布")

    # 3) 散点
    axes[1, 0].scatter(
        [x["view"] for x in items],
        [x["like"] for x in items],
        alpha=0.6,
        s=20,
        c="#00AEEC",
    )
    axes[1, 0].set_title("播放量 vs 点赞数")
    axes[1, 0].set_xlabel("播放量")
    axes[1, 0].set_ylabel("点赞数")

    # 4) 数据摘要
    best = top[0] if top else {}  # 播放量最高的视频（榜单为空时给空字典）
    lines = [  # 组装 6 行摘要文本
        f"榜单条数：{len(items)}",
        f"总播放量：{format_cn(sum(x['view'] for x in items))}",
        f"总点赞数：{format_cn(sum(x['like'] for x in items))}",
        f"播放最高：{_short_title(best.get('title', ''), 12)}",
        f"最高播放：{format_cn(best.get('view', 0))}",
        f"最多分区：{areas[0] if areas else '-'}",
    ]
    axes[1, 1].axis("off")  # 关掉坐标轴，把子图当画布用
    # 在空白子图左上角绘制文本版数据摘要
    axes[1, 1].text(0.05, 0.95, "\n".join(lines), va="top", fontsize=13, linespacing=2)
    axes[1, 1].set_title("数据摘要")

    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return Path(path)


def make_all(items: list[dict], out_dir: str | Path, name: str = "bili_hot") -> list[Path]:
    """生成全部四张图，返回输出文件路径列表."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)  # 输出目录不存在则自动创建
    return [  # 四张图文件名由 name 前缀拼接
        plot_top_views(items, out / f"{name}_top10.png"),
        plot_area_pie(items, out / f"{name}_areas.png"),
        plot_view_like_scatter(items, out / f"{name}_scatter.png"),
        plot_overview(items, out / f"{name}_overview.png"),
    ]
