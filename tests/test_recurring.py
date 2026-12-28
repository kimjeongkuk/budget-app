"""반복 내역 시험: 날짜 보정과 중복 방지를 확인한다."""

import tempfile
import unittest
from pathlib import Path

from budget_app.service import BudgetService
from budget_app.validators import InputError


class RecurringTest(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.service = BudgetService(Path(folder.name))
        self.service.initialize()
        self.rule = self.service.add_rule("expense", 31, 500000, "rent", "월세")

    def test_없는_날짜는_그_달의_마지막_날로_맞춘다(self) -> None:
        for month, expected in (("2026-01", "31"), ("2026-02", "28"), ("2028-02", "29"), ("2026-04", "30")):
            created, _ = self.service.apply_rules(month)
            self.assertEqual(created[0].date, f"{month}-{expected}")

    def test_같은_달에_두_번_만들지_않는다(self) -> None:
        self.assertEqual(len(self.service.apply_rules("2026-01")[0]), 1)
        self.assertEqual(self.service.apply_rules("2026-01"), ([], 1))
        # 나중에 추가한 규칙만 새로 만들어진다
        self.service.add_rule("income", 25, 3000000, "salary", "월급")
        created, skipped = self.service.apply_rules("2026-01")
        self.assertEqual(([item.memo for item in created], skipped), (["월급"], 1))

    def test_삭제한_규칙의_번호를_다시_쓰지_않는다(self) -> None:
        self.service.apply_rules("2026-01")
        self.service.remove_rule(self.rule.id)
        new = self.service.add_rule("expense", 1, 1000, "food", "")
        self.assertNotEqual(new.id, self.rule.id)
        self.assertEqual(len(self.service.apply_rules("2026-01")[0]), 1)
        with self.assertRaises(InputError):
            self.service.remove_rule("RC-999999")

    def test_규칙이_쓰는_카테고리도_보호한다(self) -> None:
        with self.assertRaises(InputError):
            self.service.remove_category("rent", None)
        self.assertEqual(self.service.remove_category("rent", "etc"), (0, 1))
        self.assertEqual(self.service.recurring.all()[0].category, "etc")


if __name__ == "__main__":
    unittest.main()
