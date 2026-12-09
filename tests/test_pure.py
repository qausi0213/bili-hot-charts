"""不联网的纯逻辑单元测试.

直接运行：python tests/test_pure.py
"""

import sys
import unittest  # Python 自带测试框架
from pathlib import Path

# 保证从项目根目录直接运行测试时也能导入项目模块
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from charts import format_cn, top_by  # noqa: E402
from scraper import parse_items  # noqa: E402


def fake_raw(code=0, items=()):
    """构造接口返回的原始 JSON 外壳，测试全程不联网."""
    return {"code": code, "message": "0", "data": {"list": list(items)}}


def fake_item(title="测试视频", area="游戏", view=1000, like=100):
    """构造一条视频的原始数据（模拟 stat/owner 嵌套结构）."""
    return {
        "title": title,
        "tname": area,
        "stat": {"view": view, "like": like, "reply": 10, "favorite": 5},
        "owner": {"name": "UP主"},
        "bvid": "BV1xx411c7mD",
    }


class TestParseItems(unittest.TestCase):
    """parse_items：正常解析 / 接口报错 / 空列表 三种情况."""

    def test_normal_parse(self):
        """正常数据：长度正确、关键字段（标题/分区/播放/点赞/链接）正确."""
        items = parse_items(fake_raw(items=[fake_item(view=5621358)]))
        self.assertEqual(len(items), 1)
        item = items[0]
        self.assertEqual(item["title"], "测试视频")
        self.assertEqual(item["area"], "游戏")
        self.assertEqual(item["view"], 5621358)
        self.assertEqual(item["like"], 100)
        self.assertTrue(item["url"].startswith("https://www.bilibili.com/video/"))

    def test_error_code_raises(self):
        """接口报错（code=-412）：应抛出 RuntimeError."""
        with self.assertRaises(RuntimeError):
            parse_items(fake_raw(code=-412))

    def test_empty_list(self):
        """空榜单：返回空列表而不是报错."""
        self.assertEqual(parse_items(fake_raw()), [])


class TestTopBy(unittest.TestCase):
    """top_by：按字段降序取前 N 条."""

    def test_top_by_sorted_desc(self):
        """三个乱序数据取前 2：应按播放量降序返回 b、c."""
        items = [
            {"title": "a", "view": 100},
            {"title": "b", "view": 900},
            {"title": "c", "view": 300},
        ]
        top = top_by(items, "view", 2)
        self.assertEqual([x["title"] for x in top], ["b", "c"])


class TestFormatCn(unittest.TestCase):
    """format_cn：万 / 亿 / 普通数字 三档格式化."""

    def test_wan(self):
        """562 万 → 562.1万."""
        self.assertEqual(format_cn(5621358), "562.1万")

    def test_yi(self):
        """1.23 亿 → 1.2亿."""
        self.assertEqual(format_cn(123456789), "1.2亿")

    def test_small(self):
        """8000（不足万）→ 原样."""
        self.assertEqual(format_cn(8000), "8000")


if __name__ == "__main__":
    unittest.main()  # 直接运行本文件即执行全部测试
