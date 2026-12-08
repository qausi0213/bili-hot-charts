"""B站热榜爬虫+可视化 命令行入口.

用法：
    python main.py fetch      仅抓取并缓存数据
    python main.py show       用本地缓存画图（可离线演示）
    python main.py run        抓取+画图（答辩演示用这一条）
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from charts import format_cn, make_all, setup_chinese_font
from scraper import fetch_popular, load_cache, load_cache_payload, save_cache

OUT_DIR = Path(__file__).parent / "output"
CACHE_FILE = OUT_DIR / "bili_hot_cache.json"


def safe_print(text: str) -> None:
    """打印文本，自动替换当前控制台编码无法显示的字符（兼容 GBK 控制台）."""
    encoding = getattr(sys.stdout, "encoding", None) or "utf-8"
    sys.stdout.write(text.encode(encoding, errors="replace").decode(encoding) + "\n")


def print_top(items: list[dict], n: int = 5) -> None:
    """控制台打印榜单摘要."""
    safe_print(f"共 {len(items)} 条上榜视频，TOP{n}：")
    for i, x in enumerate(items[:n], 1):
        safe_print(
            f"  {i}. 《{x['title']}》 [{x['area']}] "
            f"播放 {format_cn(x['view'])}  点赞 {format_cn(x['like'])}"
        )


def cmd_fetch(args: argparse.Namespace) -> None:
    safe_print("正在抓取 B站综合热门榜...")
    items = fetch_popular(args.count)
    save_cache(items, CACHE_FILE)
    print_top(items)
    safe_print(f"数据已缓存到 {CACHE_FILE}")


def cmd_show(args: argparse.Namespace) -> None:
    setup_chinese_font()
    payload = load_cache_payload(CACHE_FILE)
    items = payload.get("items") or []
    fetched_at = payload.get("fetched_at", "未知时间")
    safe_print(f"使用缓存数据（抓取时间 {fetched_at}）")
    print_top(items)
    for p in make_all(items, OUT_DIR):
        safe_print(f"已生成图表：{p}")


def cmd_run(args: argparse.Namespace) -> None:
    items: list[dict] = []
    try:
        items = fetch_popular(args.count)
        save_cache(items, CACHE_FILE)
        safe_print("[OK] 实时抓取成功")
    except Exception as exc:  # 网络失败时降级到本地缓存，保证演示不中断
        safe_print(f"[警告] 实时抓取失败（{exc}），尝试使用本地缓存...")
        if CACHE_FILE.exists():
            items = load_cache(CACHE_FILE)
        if not items:
            safe_print("[失败] 没有可用缓存，演示失败。请联网后重试。")
            sys.exit(1)
    setup_chinese_font()
    print_top(items)
    safe_print("[OK] 图表已生成：")
    for p in make_all(items, OUT_DIR):
        safe_print(f"  {p}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="B站热榜爬虫+可视化")
    sub = parser.add_subparsers(dest="command", required=True)

    p_fetch = sub.add_parser("fetch", help="抓取并缓存热门榜数据")
    p_fetch.add_argument("--count", type=int, default=50, help="抓取条数（≤50）")
    p_fetch.set_defaults(func=cmd_fetch)

    p_show = sub.add_parser("show", help="用本地缓存画图（可离线）")
    p_show.set_defaults(func=cmd_show)

    p_run = sub.add_parser("run", help="抓取+画图（演示用）")
    p_run.add_argument("--count", type=int, default=50, help="抓取条数（≤50）")
    p_run.set_defaults(func=cmd_run)

    return parser


if __name__ == "__main__":
    args = build_parser().parse_args()
    args.func(args)
