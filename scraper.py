"""B站热门榜数据抓取模块.

只做一件事：从 B站官方热门接口抓取榜单数据，整理成规整的 Python 字典列表。
本模块不依赖 matplotlib，方便单独测试与复用。
"""

from __future__ import annotations

import json  # 缓存读写用 JSON 格式
from datetime import datetime  # 记录抓取时间
from pathlib import Path  # 处理缓存文件路径
from typing import Any  # 类型标注

import requests  # 第三方 HTTP 库（requirements.txt 中声明）

# B站官方「综合热门」接口，无需登录即可访问
API_URL = "https://api.bilibili.com/x/web-interface/popular"
# 带上浏览器 UA 和来源页，降低被反爬拦截的概率
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Referer": "https://www.bilibili.com/",
}
TIMEOUT = 10  # 请求超时 10 秒，避免网络异常时卡死


def normalize_item(raw: dict[str, Any]) -> dict[str, Any]:
    """把接口返回的单条视频数据整理成规整字典."""
    # 播放/点赞等数据嵌在 stat、UP主信息嵌在 owner，这里统一拍平；视频链接由 bvid 拼接
    stat = raw.get("stat") or {}  # get 防缺失；or {} 防接口返回 null
    owner = raw.get("owner") or {}
    return {
        "title": str(raw.get("title", "")).strip(),  # 标题去首尾空格
        "area": str(raw.get("tname", "")).strip(),  # 分区名（接口里叫 tname）
        "view": int(stat.get("view", 0)),  # 数值字段统一转 int，缺省 0
        "like": int(stat.get("like", 0)),
        "reply": int(stat.get("reply", 0)),
        "favorite": int(stat.get("favorite", 0)),
        "owner": str(owner.get("name", "")),
        "bvid": str(raw.get("bvid", "")),
        "url": f"https://www.bilibili.com/video/{raw.get('bvid', '')}",  # 由 bvid 拼出播放页链接
    }


def parse_items(raw: dict[str, Any]) -> list[dict[str, Any]]:
    """解析接口原始 JSON，返回规整的视频列表；接口报错时抛出异常."""
    if raw.get("code") != 0:  # B站接口约定：code=0 成功，非 0（如风控 -412）即失败
        raise RuntimeError(
            f"B站接口返回错误 code={raw.get('code')}，message={raw.get('message')}"
        )
    data = raw.get("data") or {}
    items = data.get("list") or []  # 榜单在 data.list，空则空列表
    return [normalize_item(item) for item in items]  # 列表推导式逐条拍平


def fetch_popular(count: int = 50) -> list[dict[str, Any]]:
    """抓取 B站综合热门榜前 count 条（接口一次最多 50 条）."""
    params = {"ps": min(count, 50), "pn": 1}  # ps=条数（min 兜底不超过接口上限）
    resp = requests.get(API_URL, headers=HEADERS, params=params, timeout=TIMEOUT)
    resp.raise_for_status()  # HTTP 状态异常直接抛错，交给上层做降级处理
    return parse_items(resp.json())  # 把响应体解析成 dict 再规整


def save_cache(items: list[dict[str, Any]], path: str | Path) -> Path:
    """把榜单数据连同抓取时间写入 JSON 文件，供离线演示使用."""
    payload = {  # 缓存文件结构：抓取时间 + 条数 + 完整列表
        "fetched_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "count": len(items),
        "items": items,
    }
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)  # 自动创建 output 目录
    # ensure_ascii=False 让中文原样保存；indent=2 便于直接打开查看
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def load_cache(path: str | Path) -> list[dict[str, Any]]:
    """读取本地缓存的榜单 JSON，返回视频列表."""
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    return payload.get("items", [])


def load_cache_payload(path: str | Path) -> dict[str, Any]:
    """读取本地缓存 JSON 的完整内容（含抓取时间）."""
    return json.loads(Path(path).read_text(encoding="utf-8"))
