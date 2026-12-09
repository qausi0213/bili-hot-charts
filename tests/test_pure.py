"""不联网的纯逻辑单元测试.

直接运行：python tests/test_pure.py
"""

import sys
import unittest
from pathlib import Path

# 保证从项目根目录直接运行测试时也能导入项目模块
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from charts import format_cn, top_by  # noqa: E402
from scraper import parse_items  # noqa: E402


def fake_raw(code=0, items=()):
    return {"code": code, "message": "0", "data": {"list": list(items)}}


def fake_item(title="测试视频", area="游戏", view=1000, like=100):
    return {
        "title": title,
        "tname": area,
        "stat": {"view": view, "like": like, "reply": 10, "favorite": 5},
        "owner": {"name": "UP主"},
        "bvid": "BV1xx411c7mD",
    }


class TestParseItems(unittest.TestCase):
    def test_normal_parse(self):
        items = parse_items(fake_raw(items=[fake_item(view=5621358)]))
        self.assertEqual(len(items), 1)
        item = items[0]
        self.assertEqual(item["title"], "测试视频")
        self.assertEqual(item["area"], "游戏")
        self.assertEqual(item["view"], 5621358)
        self.assertEqual(item["like"], 100)
        self.assertTrue(item["url"].startswith("https://www.bilibili.com/video/"))

    def test_error_code_raises(self):
        with self.assertRaises(RuntimeError):
            parse_items(fake_raw(code=-412))

    def test_empty_list(self):
        self.assertEqual(parse_items(fake_raw()), [])


class TestTopBy(unittest.TestCase):
    def test_top_by_sorted_desc(self):
        items = [
            {"title": "a", "view": 100},
            {"title": "b", "view": 900},
            {"title": "c", "view": 300},
        ]
        top = top_by(items, "view", 2)
        self.assertEqual([x["title"] for x in top], ["b", "c"])


class TestFormatCn(unittest.TestCase):
    def test_wan(self):
        self.assertEqual(format_cn(5621358), "562.1万")

    def test_yi(self):
        self.assertEqual(format_cn(123456789), "1.2亿")

    def test_small(self):
        self.assertEqual(format_cn(8000), "8000")


if __name__ == "__main__":
    unittest.main()
