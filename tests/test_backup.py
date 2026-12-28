"""백업 시험: 만든 백업으로 데이터를 되돌릴 수 있는지 확인한다."""

import tempfile
import unittest
from pathlib import Path

from budget_app.backup import create_backup, restore_backup
from budget_app.service import BudgetService
from budget_app.validators import InputError


class BackupTest(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.data_dir = Path(folder.name)
        self.service = BudgetService(self.data_dir)
        self.service.initialize()
        self.first = self.service.add_transaction("2026-01-01", "expense", "food", 1000, "아침", [])

    def test_삭제하고_손상돼도_백업으로_되돌린다(self) -> None:
        saved = create_backup(self.data_dir)
        self.service.delete_transaction(self.first.id)
        (self.data_dir / "categories.jsonl").write_text("깨진 줄\n", encoding="utf-8")
        before = restore_backup(self.data_dir, saved)
        self.assertEqual(self.service.list_recent(10), [self.first])
        self.assertIn("food", self.service.categories.names())
        self.assertTrue(before is not None and before.exists())

    def test_연달아_백업해도_덮어쓰지_않는다(self) -> None:
        self.assertEqual(len({create_backup(self.data_dir) for _ in range(3)}), 3)

    def test_잘못된_파일이면_데이터를_바꾸지_않는다(self) -> None:
        wrong = self.data_dir / "wrong.zip"
        wrong.write_text("ZIP이 아님", encoding="utf-8")
        for source in (wrong, self.data_dir / "none.zip"):
            with self.assertRaises(InputError):
                restore_backup(self.data_dir, source)
        self.assertEqual(self.service.list_recent(10), [self.first])


if __name__ == "__main__":
    unittest.main()
