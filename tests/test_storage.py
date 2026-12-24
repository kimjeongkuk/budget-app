"""저장소 시험: 임시 폴더를 쓰므로 실제 가계부 데이터는 건드리지 않는다."""

import tempfile
import unittest
from pathlib import Path

from budget_app.models import Transaction
from budget_app.storage import (
    BudgetStore,
    CategoryStore,
    StorageError,
    TransactionRepository,
    read_jsonl,
    rewrite_jsonl,
)


class StorageTest(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)  # 시험이 끝나면 임시 폴더를 지운다
        self.data_dir = Path(folder.name) / "data"

    def test_거래를_저장하고_다시_읽는다(self) -> None:
        repo = TransactionRepository(self.data_dir)
        first = Transaction(repo.next_id(), "expense", "2024-01-15", 15000, "food", "점심", ["meal"])
        repo.add(first)
        # 저장소를 새로 만들어도(=프로그램을 다시 켜도) 데이터가 남아 있어야 한다
        reopened = TransactionRepository(self.data_dir)
        self.assertEqual(list(reopened.iter_all()), [first])
        self.assertEqual(reopened.next_id(), "TX-000002")

    def test_제너레이터는_한_건씩_꺼낸다(self) -> None:
        path = self.data_dir / "sample.jsonl"
        rewrite_jsonl(path, [{"n": 1}, {"n": 2}])
        rows = read_jsonl(path)
        self.assertEqual(next(rows), {"n": 1})
        self.assertEqual(next(rows), {"n": 2})
        rows.close()

    def test_파일_세_개로_나누어_저장한다(self) -> None:
        TransactionRepository(self.data_dir).add(
            Transaction("TX-000001", "income", "2024-01-01", 1000, "salary")
        )
        CategoryStore(self.data_dir).add("food")
        BudgetStore(self.data_dir).set("2024-01", 500000)
        names = sorted(path.name for path in self.data_dir.iterdir())
        self.assertEqual(names, ["budgets.jsonl", "categories.jsonl", "transactions.jsonl"])

    def test_같은_달_예산은_바뀐다(self) -> None:
        store = BudgetStore(self.data_dir)
        store.set("2024-01", 500000)
        store.set("2024-01", 600000)
        self.assertEqual(store.all(), {"2024-01": 600000})

    def test_다시_쓰다가_실패해도_원본은_남는다(self) -> None:
        path = self.data_dir / "sample.jsonl"
        rewrite_jsonl(path, [{"n": 1}])

        def broken_rows():
            yield {"n": 99}
            raise RuntimeError("쓰는 도중 문제 발생")

        with self.assertRaises(RuntimeError):
            rewrite_jsonl(path, broken_rows())
        self.assertEqual(list(read_jsonl(path)), [{"n": 1}])

    def test_손상된_줄은_알려_준다(self) -> None:
        path = self.data_dir / "sample.jsonl"
        self.data_dir.mkdir()
        path.write_text('{"n": 1}\n깨진 줄\n', encoding="utf-8")
        with self.assertRaises(StorageError):
            list(read_jsonl(path))


if __name__ == "__main__":
    unittest.main()