"""通过真实 CLI 验证校园导航的交互、输出与退出状态。"""

import argparse
import re
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
COMMAND = [sys.executable, "main.py", "app/campus_navigator.wyj"]
PLACES = (
    ("校门", "出入口"), ("教学楼", "教学区"), ("图书馆", "学习区"),
    ("宿舍", "生活区"), ("食堂", "生活区"), ("实验楼", "教学区"),
    ("操场", "运动区"), ("体育馆", "运动区"), ("校医院", "服务区"),
    ("行政楼", "服务区"), ("咖啡厅", "生活区"), ("东门", "出入口"),
)
# 取自题目地图，只用于核查输出道路、逐段是否合法和长度之和。
ROADS = (
    (0, 1, 120), (1, 2, 180), (0, 3, 150), (1, 4, 100), (2, 5, 160),
    (3, 4, 90), (4, 5, 140), (3, 6, 200), (4, 7, 110), (5, 8, 130),
    (6, 7, 160), (7, 8, 100), (9, 0, 220), (9, 1, 230), (9, 3, 250),
    (10, 4, 210), (10, 5, 220), (10, 7, 200), (11, 2, 240), (11, 8, 260),
)
BASE_ROUTE = "宿舍 → 食堂 → 教学楼 → 图书馆"
DETOUR = "宿舍 → 食堂 → 实验楼 → 图书馆"


class CampusTests(unittest.TestCase):
    show_io = False

    def session(self, *entries):
        stdin = "\n".join(map(str, entries)) + "\n"
        result = subprocess.run(
            COMMAND, cwd=ROOT, input=stdin, capture_output=True,
            encoding="utf-8", timeout=10,
        )
        if self.show_io:
            print(
                f"\n{self._testMethodName}\nstdin = {stdin!r}\n"
                f"CLI exit = {result.returncode}\nstderr = {result.stderr!r}\n"
                f"stdout:\n{result.stdout}", flush=True,
            )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        self.assertTrue(result.stdout.endswith("感谢使用，校园导航已退出。\n"))
        return result.stdout

    def includes(self, output, *lines):
        for line in lines:
            with self.subTest(expected=line):
                self.assertIn(line, output)

    def check_itinerary(self, output):
        # 最短距离为独立手算常量。仅验证所报路线，无搜索或最短路计算。
        expected = (("宿舍", "食堂", 90), ("食堂", "图书馆", 280), ("图书馆", "体育馆", 390))
        weights = {
            frozenset((PLACES[a][0], PLACES[b][0])): distance
            for a, b, distance in ROADS
        }
        segments = re.findall(r"第 (\d+) 段：([^\n]+)（(\d+) 米）", output)
        self.assertEqual(len(segments), len(expected))
        for i, ((number, route, displayed), (start, end, distance)) in enumerate(
            zip(segments, expected), start=1,
        ):
            with self.subTest(segment=i):
                stops = route.split(" → ")
                self.assertEqual((int(number), stops[0], stops[-1]), (i, start, end))
                self.assertEqual(int(displayed), distance)
                edges = [frozenset((a, b)) for a, b in zip(stops, stops[1:])]
                self.assertTrue(all(edge in weights for edge in edges), route)
                self.assertEqual(sum(weights[edge] for edge in edges), distance)
        self.includes(output, "行程总距离：760 米", "行程预计步行时间：10.13 分钟")

    def test_T01_start_and_exit(self):
        self.includes(self.session(0), "WYJ Campus Navigator v1.0", "[9] 地图统计信息")

    def test_T02_map_and_places(self):
        output = self.session(1, 2, 0)
        self.includes(output, "校门 ---- 教学楼 ---- 图书馆", "行政楼连接校门、教学楼和宿舍。",
                      "咖啡厅连接食堂、实验楼和体育馆。", "东门连接图书馆和校医院。")
        for i, (name, category) in enumerate(PLACES):
            self.assertIn(f"{i} | {name} | {category}\n", output)
        for i, (a, b, distance) in enumerate(ROADS):
            self.assertIn(f"{i} | {PLACES[a][0]} ↔ {PLACES[b][0]} | {distance} 米 | 开放\n", output)

    def test_T03_search(self):
        output = self.session(3, "咖啡", 3, "教学区", 3, "停车场", 3, "", 0)
        self.includes(output, "10 | 咖啡厅 | 生活区\n匹配地点数：1",
                      "1 | 教学楼 | 教学区\n5 | 实验楼 | 教学区\n匹配地点数：2",
                      "未找到匹配地点。", "搜索关键词不能为空。")

    def test_T04_shortest(self):
        self.includes(self.session(4, "宿舍", "图书馆", 0),
                      "起点：宿舍，终点：图书馆", f"路线：{BASE_ROUTE}\n",
                      "宿舍 → 食堂：90 米", "食堂 → 教学楼：100 米", "教学楼 → 图书馆：180 米",
                      "最短总距离：370 米", "经过地点数量：4", "经过道路数量：3",
                      "预计步行时间：4.93 分钟")

    def test_T05_same_place(self):
        self.includes(self.session(4, "+03", "宿舍", 0), "路线：宿舍\n", "最短总距离：0 米",
                      "经过地点数量：1", "经过道路数量：0", "预计步行时间：0.0 分钟")

    def test_T06_closure_both_directions(self):
        output = self.session(6, 3, 4, 3, 2, 4, 2, 3, 0)
        self.includes(output, "3 | 教学楼 ↔ 食堂 | 100 米 | 封闭", f"路线：{DETOUR}",
                      "路线：图书馆 → 实验楼 → 食堂 → 宿舍")
        self.assertEqual(output.count("最短总距离：390 米"), 2)

    def test_T07_comparison_preserves_closure(self):
        output = self.session(6, 3, 8, 3, 2, 4, 3, 2, 0)
        self.includes(output, f"原始最短路线：{BASE_ROUTE}（370 米）",
                      f"当前最短路线：{DETOUR}（390 米）", "额外步行距离：20 米",
                      "额外步行时间：0.27 分钟", "距离增加比例：5.41%", "最短总距离：390 米")

    def test_T08_restore(self):
        self.includes(self.session(6, 3, 7, 3, 4, 3, 2, 0),
                      "道路状态已更新。\n3 | 教学楼 ↔ 食堂 | 100 米 | 开放",
                      f"路线：{BASE_ROUTE}", "最短总距离：370 米")

    def test_T09_ordered_itinerary(self):
        output = self.session(5, "宿舍", 3, "食堂", "图书馆", "体育馆", 0)
        self.check_itinerary(output)

    def test_T10_unreachable(self):
        output = self.session(6, 1, 6, 4, 6, 18, 4, 3, 2, 4, 2, 3, 0)
        self.assertEqual(output.count("两地点不可达。"), 2)
        self.assertNotIn("最短总距离：", output)

    def test_T11_invalid_and_duplicate(self):
        output = self.session(
            "abc", 10, 6, "a", 7, -1, 6, 20, 6, "9" * 4400,
            6, 3, 6, 3, 7, 3, 7, 3, 4, "未知地点", 4, 3, 12,
            5, 3, "两", 5, 3, 0, 5, 3, 13, 5, 3, 1, "未知目的地", 0,
        )
        self.assertEqual(output.count("无效菜单选项"), 2)
        self.assertEqual(output.count("道路编号无效"), 4)
        self.assertEqual(output.count("地点不存在"), 3)
        self.assertEqual(output.count("目的地数量无效"), 3)
        self.includes(output, "该道路已封闭。", "该道路已开放。")

    def test_T12_statistics_and_map_status(self):
        output = self.session(9, 6, 3, 9, 1, 7, 3, 9, 0)
        initial = ("地点总数：12\n道路总数：20\n开放道路数量：20\n封闭道路数量：0\n"
                   "开放道路总长度：3470 米\n封闭道路列表：\n无封闭道路。")
        self.assertEqual(output.count(initial), 2)
        self.includes(output, "开放道路数量：19\n封闭道路数量：1\n开放道路总长度：3370 米\n"
                      "封闭道路列表：\n3 | 教学楼 ↔ 食堂 | 100 米 | 封闭",
                      "2 | 校门 ↔ 宿舍 | 150 米 | 开放\n3 | 教学楼 ↔ 食堂 | 100 米 | 封闭")

    def test_T13_comparison_boundaries(self):
        output = self.session(8, 3, 3, 6, 1, 6, 4, 6, 18, 8, 3, 2, 0)
        self.includes(output, "原始距离为 0 米，距离增加比例不适用。",
                      f"原始最短路线：{BASE_ROUTE}（370 米）", "当前路线不可达，无法计算增加量。")
        self.assertEqual(output.count("额外步行距离："), 1)

    def test_T14_failed_itinerary_has_no_summary(self):
        output = self.session(6, 1, 6, 4, 6, 18, 5, 3, 2, 4, 2, 0)
        self.includes(output, "行程无法完成，第 2 段不可达：食堂 → 图书馆")
        self.assertNotIn("行程总距离：", output)

    def test_T15_live_demo_in_one_session(self):
        output = self.session(4, 3, 2, 6, 3, 4, 3, 2, 8, 3, 2, 7, 3, 4, 3, 2,
                              5, 3, 3, 4, 2, 7, 0)
        self.assertEqual(re.findall(r"最短总距离：(\d+) 米", output), ["370", "390", "370"])
        self.includes(output, "额外步行距离：20 米", "额外步行时间：0.27 分钟", "距离增加比例：5.41%")
        self.check_itinerary(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--show-io", action="store_true", help="显示各用例的实际输入、输出和子进程退出码")
    CampusTests.show_io = parser.parse_args().show_io
    unittest.main(argv=[sys.argv[0]], verbosity=2)
