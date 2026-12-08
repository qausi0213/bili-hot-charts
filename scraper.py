"""B站热门榜数据抓取模块.

只做一件事：从 B站官方热门接口抓取榜单数据，整理成规整的 Python 字典列表。
本模块不依赖 matplotlib，方便单独测试与复用。
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

import requests

API_URL = "https://api.bilibili.com/x/web-interface/popular"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Referer": "https://www.bilibili.com/",
}
TIMEOUT = 10


def normalize_item(raw: dict[str, Any]) -> dict[str, Any]:
    """把接口返回的单条视频数据整理成规整字典."""
    stat = raw.get("stat") or {}
    owner = raw.get("owner") or {}
    return {
        "title": str(raw.get("title", "")).strip(),
        "area": str(raw.get("tname", "")).strip(),
        "view": int(stat.get("view", 0)),
        "like": int(stat.get("like", 0)),
        "reply": int(stat.get("reply", 0)),
        "favorite": int(stat.get("favorite", 0)),
        "owner": str(owner.get("name", "")),
        "bvid": str(raw.get("bvid", "")),
        "url": f"https://www.bilibili.com/video/{raw.get('bvid', '')}",
    }


def parse_items(raw: dict[str, Any]) -> list[dict[str, Any]]:
    """解析接口原始 JSON，返回规整的视频列表；接口报错时抛出异常."""
    if raw.get("code") != 0:
        raise RuntimeError(
            f"B站接口返回错误 code={raw.get('code')}，message={raw.get('message')}"
        )
    data = raw.get("data") or {}
    items = data.get("list") or []
    return [normalize_item(item) for item in items]


def fetch_popular(count: int = 50) -> list[dict[str, Any]]:
    """抓取 B站综合热门榜前 count 条（接口一次最多 50 条）."""
    params = {"ps": min(count, 50), "pn": 1}
    resp = requests.get(API_URL, headers=HEADERS, params=params, timeout=TIMEOUT)
    resp.raise_for_status()
    return parse_items(resp.json())


def save_cache(items: list[dict[str, Any]], path: str | Path) -> Path:
    """把榜单数据连同抓取时间写入 JSON 文件，供离线演示使用."""
    payload = {
        "fetched_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "count": len(items),
        "items": items,
    }
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def load_cache(path: str | Path) -> list[dict[str, Any]]:
    """读取本地缓存的榜单 JSON，返回视频列表."""
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    return payload.get("items", [])


def load_cache_payload(path: str | Path) -> dict[str, Any]:
    """读取本地缓存 JSON 的完整内容（含抓取时间）."""
    return json.loads(Path(path).read_text(encoding="utf-8"))
