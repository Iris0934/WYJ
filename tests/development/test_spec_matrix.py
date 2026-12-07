"""验证 LANGUAGE.md §16.2 到开发任务卡的追溯关系。

本模块覆盖规范与实现计划之间的映射，供各阶段回归时发现漏项、
重复编号或无效责任卡。输入只使用随仓库版本保存的文档。
"""

from collections import Counter
from pathlib import Path
import re
import unittest


class SpecMatrixTests(unittest.TestCase):
    """检查规范矩阵编号及责任卡的工程约束。"""

    @classmethod
    def setUpClass(cls):
        """从仓库根目录读取规范、实现计划与任务状态表。"""
        root = Path(__file__).resolve().parents[2]
        language = (root / "LANGUAGE.md").read_text(encoding="utf-8-sig")
        plan = (root / "docs" / "IMPLEMENTATION_PLAN.md").read_text(
            encoding="utf-8-sig"
        )
        status = (root / "docs" / "TASK_STATUS.md").read_text(encoding="utf-8-sig")

        _, _, section = language.partition("### 16.2 ")
        matrix, _, _ = section.partition("### 16.3 ")
        cls.spec_ids = re.findall(r"^\| ([A-Z]\d{2}) \|", matrix, re.MULTILINE)
        cls.plan_rows = re.findall(
            r"^\| ([A-Z]\d{2}) \| ([^|]+) \| [^|]+ \| ([^|]+) \|$",
            plan,
            re.MULTILINE,
        )
        cls.task_ids = set(re.findall(r"^\| (\d{2}-\d{2}) \|", status, re.MULTILINE))

    def test_plan_contains_every_spec_id_once(self):
        """规范和计划中的行必须一一对应，防止遗漏或重复。"""
        self.assertTrue(self.spec_ids, "未找到 LANGUAGE.md §16.2 的矩阵编号")
        self.assertEqual(len(self.spec_ids), len(set(self.spec_ids)))
        self.assertEqual(
            Counter(case_id for case_id, _, _ in self.plan_rows),
            Counter(self.spec_ids),
        )

    def test_responsible_tasks_exist_and_match_the_listed_phases(self):
        """责任卡须来自任务状态表，并覆盖该行所列阶段。"""
        self.assertTrue(self.plan_rows, "未找到实现计划中的责任任务卡")
        for case_id, phase_list, task_list in self.plan_rows:
            with self.subTest(case_id=case_id):
                phases = set(phase_list.split("、"))
                tasks = task_list.split("、")
                self.assertEqual(len(tasks), len(set(tasks)))
                self.assertLessEqual(set(tasks), self.task_ids)
                self.assertEqual({task.split("-")[0] for task in tasks}, phases)
