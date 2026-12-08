"""B站热榜可视化模块.

把 scraper 抓到的榜单数据画成四张中文图表：
1. 播放量 TOP10 横向条形图
2. 上榜视频分区占比饼图
3. 播放量-点赞数散点图
4. 2x2 总览图
"""

from __future__ import annotations

import os
from collections import Counter
from pathlib import Path

# matplotlib 的配置/字体缓存写到项目内目录，避免用户目录无写权限时报错
os.environ.setdefault("MPLCONFIGDIR", str(Path(__file__).parent / ".mplconfig"))

import matplotlib

matplotlib.use("Agg")  # 无窗口后台渲染，直接输出 PNG 文件

import matplotlib.pyplot as plt
from matplotlib import font_manager

# 常见中文字体候选（Windows 优先微软雅黑）
_FONT_CANDIDATES = [
    ("Microsoft YaHei", "msyh.ttc"),
    ("SimHei", "simhei.ttf"),
    ("KaiTi", "simkai.ttf"),
    ("DengXian", "Deng.ttf"),
]


def setup_chinese_font() -> str:
    """探测系统中文字体并启用，返回实际使用的字体名."""
    for name, filename in _FONT_CANDIDATES:
        for base in (Path("C:/Windows/Fonts"), Path("/usr/share/fonts")):
            path = base / filename
            if path.exists():
                try:
                    font_manager.fontManager.addfont(str(path))
                except Exception:
                    pass
                plt.rcParams["font.family"] = ["sans-serif"]
                plt.rcParams["font.sans-serif"] = [name]
                plt.rcParams["axes.unicode_minus"] = False
                return name
    return "sans-serif"


def format_cn(num: float) -> str:
    """把数字格式化成中文习惯：万 / 亿."""
    num = float(num)
    if num >= 1e8:
        return f"{num / 1e8:.1f}亿"
    if num >= 1e4:
        return f"{num / 1e4:.1f}万"
    return str(int(num))


def top_by(items: list[dict], key: str, n: int = 10) -> list[dict]:
    """按字段降序取前 n 条（纯函数，便于测试）."""
    return sorted(items, key=lambda x: x.get(key, 0), reverse=True)[:n]


def _short_title(title: str, limit: int = 14) -> str:
    """超长标题截断，保证图表标签不溢出."""
    return title if len(title) <= limit else title[: limit - 1] + "…"


def _pie_colors(n: int) -> list:
    return [plt.cm.Pastel1(i / max(1, n - 1)) for i in range(n)]


def _area_counts(items: list[dict], top_n: int = 8) -> tuple[list[str], list[int]]:
    """统计分区计数，返回（分区名列表, 对应数量列表），小分区合并为「其他」."""
    counts = Counter(x["area"] or "未知分区" for x in items)
    areas = [a for a, _ in counts.most_common(top_n)]
    values = [counts[a] for a in areas]
    rest = sum(counts.values()) - sum(values)
    if rest > 0:
        areas.append("其他")
        values.append(rest)
    return areas, values


def plot_top_views(items: list[dict], path: str | Path, n: int = 10) -> Path:
    """播放量 TOP10 横向条形图."""
    top = top_by(items, "view", n)
    titles = [_short_title(x["title"]) for x in reversed(top)]
    views = [x["view"] for x in reversed(top)]
    fig, ax = plt.subplots(figsize=(10, 6))
    bars = ax.barh(titles, views, color="#FB7299")  # B站粉
    ax.set_title(f"B站热榜播放量 TOP{n}")
    ax.set_xlabel("播放量")
    for bar, v in zip(bars, reversed(views)):
        ax.text(
            bar.get_width(),
            bar.get_y() + bar.get_height() / 2,
            f" {format_cn(v)}",
            va="center",
            fontsize=9,
        )
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return Path(path)


def plot_area_pie(items: list[dict], path: str | Path, top_n: int = 8) -> Path:
    """上榜视频分区占比饼图."""
    areas, values = _area_counts(items, top_n)
    fig, ax = plt.subplots(figsize=(8, 8))
    ax.pie(
        values,
        labels=areas,
        autopct="%1.1f%%",
        startangle=90,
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
        alpha=0.6,
        s=24,
        c="#00AEEC",
    )
    ax.set_title("播放量 vs 点赞数")
    ax.set_xlabel("播放量")
    ax.set_ylabel("点赞数")
    ax.ticklabel_format(style="plain", axis="both")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return Path(path)


def plot_overview(items: list[dict], path: str | Path) -> Path:
    """2x2 总览图：TOP10 + 分区饼图 + 散点 + 数据摘要."""
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    fig.suptitle("B站热榜数据总览", fontsize=16, fontweight="bold")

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
    best = top[0] if top else {}
    lines = [
        f"榜单条数：{len(items)}",
        f"总播放量：{format_cn(sum(x['view'] for x in items))}",
        f"总点赞数：{format_cn(sum(x['like'] for x in items))}",
        f"播放最高：{_short_title(best.get('title', ''), 12)}",
        f"最高播放：{format_cn(best.get('view', 0))}",
        f"最多分区：{areas[0] if areas else '-'}",
    ]
    axes[1, 1].axis("off")
    axes[1, 1].text(0.05, 0.95, "\n".join(lines), va="top", fontsize=13, linespacing=2)
    axes[1, 1].set_title("数据摘要")

    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return Path(path)


def make_all(items: list[dict], out_dir: str | Path, name: str = "bili_hot") -> list[Path]:
    """生成全部四张图，返回输出文件路径列表."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    return [
        plot_top_views(items, out / f"{name}_top10.png"),
        plot_area_pie(items, out / f"{name}_areas.png"),
        plot_view_like_scatter(items, out / f"{name}_scatter.png"),
        plot_overview(items, out / f"{name}_overview.png"),
    ]
