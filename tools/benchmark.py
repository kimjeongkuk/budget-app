"""성능 측정: 임시 폴더에 시험용 거래를 만들어 명령별 시간과 메모리를 잰다.

실행: python tools/benchmark.py          (기본 10만 건)
      python tools/benchmark.py 10000    (건수 지정)
실제 가계부 데이터(data 폴더)는 읽거나 바꾸지 않는다.
"""

import csv
import json
import sys
import tempfile
import time
import tracemalloc
from collections.abc import Callable
from dataclasses import asdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # budget_app을 찾기 위한 경로

from budget_app.csv_io import COLUMNS, read_csv  # noqa: E402
from budget_app.formatter import format_table  # noqa: E402
from budget_app.models import SearchFilter, Transaction  # noqa: E402
from budget_app.service import BudgetService  # noqa: E402
from budget_app.storage import read_jsonl, rewrite_jsonl  # noqa: E402

CATEGORIES = ("food", "transport", "rent", "etc")


def measure(action: Callable[[], object]) -> tuple[float, float]:
    """(걸린 시간 ms, 최대 메모리 KB)를 돌려준다. 메모리 측정은 속도를 늦추므로 따로 실행한다."""
    begin = time.perf_counter()
    action()
    elapsed = (time.perf_counter() - begin) * 1000
    tracemalloc.start()
    action()
    peak = tracemalloc.get_traced_memory()[1] / 1024
    tracemalloc.stop()
    return elapsed, peak


def make_items(count: int) -> list[Transaction]:
    return [
        Transaction(
            id=f"TX-{i:06d}",
            type="expense",
            date=f"2026-{i % 12 + 1:02d}-{i % 28 + 1:02d}",
            amount=i % 50000 + 1,
            category=CATEGORIES[i % 4],
            memo=f"시험용 거래 {i}",
            tags=["test"],
        )
        for i in range(1, count + 1)
    ]


def consume(rows: object) -> None:
    """제너레이터를 끝까지 한 건씩 읽는다."""
    for _ in rows:  # type: ignore[attr-defined]
        pass


def main() -> None:
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 100_000
    with tempfile.TemporaryDirectory() as folder:
        service = BudgetService(Path(folder))
        service.initialize()
        items = make_items(count)
        jsonl = service.transactions.path
        rewrite_jsonl(jsonl, (asdict(item) for item in items))
        table = Path(folder) / "sample.csv"
        with table.open("w", encoding="utf-8", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(COLUMNS)
            for item in items:
                writer.writerow([item.date, item.type, item.category, item.amount, item.memo, "test"])
        del items

        print(f"[거래 {count:,}건 측정]\n")
        middle = f"TX-{count // 2:06d}"
        actions: list[tuple[str, Callable[[], object]]] = [
            ("list (최근 10건)", lambda: service.list_recent(10)),
            ("search (12분의 1 일치)", lambda: service.search(SearchFilter(month="2026-12"))),
            ("summary (한 달)", lambda: service.summarize("2026-12")),
            ("add (1건 추가)", lambda: service.add_transaction("2026-12-28", "expense", "food", 1, "", [])),
            ("update (1건 수정)", lambda: service.update_transaction(middle, {"amount": 1})),
            ("한꺼번에 읽기 (비교용)", lambda: list(service.transactions.iter_all())),
        ]
        rows = []
        for name, action in actions:
            elapsed, peak = measure(action)
            rows.append([name, f"{elapsed:,.0f}", f"{peak:,.0f}"])
        print(format_table(["작업", "시간(ms)", "최대 메모리(KB)"], rows, right={1, 2}))

        print("\n[저장 형식 비교]\n")
        rows = []
        for name, path, reader in (("JSONL", jsonl, read_jsonl), ("CSV", table, read_csv)):
            elapsed, _ = measure(lambda: consume(reader(path)))
            rows.append([name, f"{path.stat().st_size / 1024:,.0f}", f"{elapsed:,.0f}"])
        print(format_table(["형식", "파일 크기(KB)", "한 줄씩 읽기(ms)"], rows, right={1, 2}))


if __name__ == "__main__":
    main()
