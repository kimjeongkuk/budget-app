"""CSV 시험: 내보내기와 가져오기를 임시 폴더에서 확인한다."""

import tempfile
import unittest
from pathlib import Path

from budget_app.models import SearchFilter
from budget_app.service import BudgetService
from budget_app.validators import InputError


class CsvTest(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.service = BudgetService(self.folder / "data")
        self.service.initialize()
        self.csv = self.folder / "sample.csv"

    def test_내보낸_파일을_다시_가져오면_내용이_같다(self) -> None:
        self.service.add_transaction("2026-01-05", "expense", "food", 1000, "김밥, 라면", ["a", "b"])
        self.service.add_transaction("2026-02-05", "expense", "food", 2000, "다른 달", [])
        self.assertEqual(self.service.export_csv(self.csv, SearchFilter(month="2026-01")), 1)
        other = BudgetService(self.folder / "other")
        other.initialize()
        self.assertEqual(other.import_csv(self.csv), (1, []))
        self.assertEqual(other.list_recent(1), [self.service.get_transaction("TX-000001")])

    def test_잘못된_줄은_건너뛰고_이유를_알린다(self) -> None:
        self.csv.write_text(
            "date,type,category,amount\n2026-01-01,expense,food,100\n"
            "2026-01-02,expense,game,100\n2026-01-03,expense,food,-5\n",
            encoding="utf-8",
        )
        imported, skipped = self.service.import_csv(self.csv)
        self.assertEqual((imported, len(skipped)), (1, 2))
        self.assertIn("3번째 줄", skipped[0])

    def test_읽을_수_없는_파일이면_아무것도_추가하지_않는다(self) -> None:
        with self.assertRaises(InputError):
            self.service.import_csv(self.folder / "none.csv")
        self.csv.write_text("date,amount\n2026-01-01,100\n", encoding="utf-8")
        with self.assertRaises(InputError):  # 필수 열 누락
            self.service.import_csv(self.csv)
        self.csv.write_bytes("date,type,category,amount,memo\n2026-01-01,expense,food,1,점심\n".encode("cp949"))
        with self.assertRaises(InputError):  # UTF-8이 아님
            self.service.import_csv(self.csv)
        self.assertEqual(self.service.list_recent(10), [])

    def test_csv가_아닌_파일에는_쓰지_않는다(self) -> None:
        with self.assertRaises(InputError):
            self.service.export_csv(self.folder / "data" / "transactions.jsonl", SearchFilter())


if __name__ == "__main__":
    unittest.main()
