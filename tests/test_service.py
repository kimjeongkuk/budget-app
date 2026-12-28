"""서비스 시험: 임시 폴더에서 수정과 삭제를 확인한다."""

import tempfile
import unittest
from pathlib import Path

from budget_app.formatter import format_summary
from budget_app.models import SearchFilter
from budget_app.service import BudgetService
from budget_app.validators import InputError


class ServiceTest(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.service = BudgetService(Path(folder.name))
        self.service.initialize()
        self.first = self.service.add_transaction("2026-01-01", "expense", "food", 1000, "아침", [])
        self.second = self.service.add_transaction("2026-01-02", "expense", "rent", 2000, "", [])

    def test_최신순으로_정렬한다(self) -> None:
        self.assertEqual(self.service.list_recent(10), [self.second, self.first])
        self.assertEqual(self.service.list_recent(1), [self.second])

    def test_지정한_항목만_수정한다(self) -> None:
        changed = self.service.update_transaction(self.first.id, {"amount": 1500})
        self.assertEqual((changed.amount, changed.memo), (1500, "아침"))
        self.assertEqual(self.service.list_recent(10), [self.second, changed])

    def test_해당_거래만_삭제한다(self) -> None:
        self.service.delete_transaction(self.first.id)
        self.assertEqual(self.service.list_recent(10), [self.second])

    def test_없는_id는_오류이고_데이터는_그대로다(self) -> None:
        with self.assertRaises(InputError):
            self.service.update_transaction("TX-999999", {"amount": 1})
        with self.assertRaises(InputError):
            self.service.delete_transaction("TX-999999")
        self.assertEqual(len(self.service.list_recent(10)), 2)

    def test_조건으로_검색한다(self) -> None:
        third = self.service.add_transaction("2026-01-03", "income", "salary", 9000, "월급", ["회사"])
        search = self.service.search
        self.assertEqual(search(SearchFilter(date_from="2026-01-02")), [third, self.second])
        self.assertEqual(search(SearchFilter(date_to="2026-01-01")), [self.first])
        self.assertEqual(search(SearchFilter(category="rent")), [self.second])
        self.assertEqual(search(SearchFilter(type="income")), [third])
        self.assertEqual(search(SearchFilter(keyword="아침")), [self.first])
        self.assertEqual(search(SearchFilter(tag="회사")), [third])
        # 조건이 여러 개면 모두 만족해야 한다
        self.assertEqual(search(SearchFilter(type="expense", keyword="월급")), [])

    def test_월별로_합계를_낸다(self) -> None:
        self.service.add_transaction("2026-01-31", "income", "salary", 9000, "", [])
        self.service.add_transaction("2026-01-15", "expense", "food", 5000, "", [])
        self.service.add_transaction("2026-02-01", "expense", "food", 7777, "다른 달", [])
        summary = self.service.summarize("2026-01")
        self.assertEqual((summary.income, summary.expense, summary.balance), (9000, 8000, 1000))
        self.assertEqual(summary.top_categories(1), [("food", 6000)])
        self.assertEqual(self.service.summarize("2025-01").count, 0)

    def test_예산을_넘으면_경고한다(self) -> None:
        # 2026-01 지출 합계는 3000원
        self.assertNotIn("예산", format_summary(self.service.summarize("2026-01"), 5))
        self.service.budgets.set("2026-01", 6000)
        text = format_summary(self.service.summarize("2026-01"), 5)
        self.assertIn("사용률 50.0%", text)
        self.assertNotIn("[경고]", text)
        self.service.budgets.set("2026-01", 2000)
        self.assertIn("[경고] 예산을 1,000원 초과", format_summary(self.service.summarize("2026-01"), 5))

    def test_사용_중인_카테고리는_대체해야_삭제된다(self) -> None:
        with self.assertRaises(InputError):
            self.service.remove_category("food", None)
        self.assertIn("food", self.service.categories.names())
        self.assertEqual(self.service.remove_category("food", "etc"), (1, 0))
        self.assertNotIn("food", self.service.categories.names())
        self.assertEqual(self.service.get_transaction(self.first.id).category, "etc")
        # 사용하지 않는 카테고리는 바로 삭제된다
        self.assertEqual(self.service.remove_category("salary", None), (0, 0))


if __name__ == "__main__":
    unittest.main()
