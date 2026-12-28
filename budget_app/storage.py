"""저장소 계층: JSONL 파일을 읽고 쓰는 일만 담당한다."""

import json
import os
from collections.abc import Iterable, Iterator
from dataclasses import asdict, replace
from itertools import chain
from pathlib import Path

from budget_app.models import RecurringRule, Transaction


class StorageError(Exception):
    """저장 파일 오류. 원인(message)과 해결 힌트(hint)를 함께 담는다."""

    def __init__(self, message: str, hint: str) -> None:
        super().__init__(message)
        self.hint = hint


def read_jsonl(path: Path) -> Iterator[dict]:
    """파일을 한 줄씩 읽어 하나씩 내보내는 제너레이터."""
    if not path.exists():
        return
    with path.open(encoding="utf-8") as file:
        for number, line in enumerate(file, start=1):  # 한 번에 한 줄만 메모리에 올린다
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                raise StorageError(
                    f"{path.name} {number}번째 줄이 손상되었습니다.",
                    "그 줄을 고치거나 백업 파일로 되돌리세요.",
                ) from None
            yield row  # 한 건을 내보내고, 다음 요청이 올 때까지 여기서 멈춘다


def to_line(row: dict) -> str:
    """데이터 1건을 JSONL 한 줄로 바꾼다. ensure_ascii=False: 한글을 그대로 저장."""
    return json.dumps(row, ensure_ascii=False) + "\n"


def append_jsonl(path: Path, row: dict) -> None:
    """파일 끝에 한 줄을 추가한다."""
    path.parent.mkdir(parents=True, exist_ok=True)  # 저장 폴더가 없으면 만든다
    with path.open("a", encoding="utf-8") as file:
        file.write(to_line(row))


def rewrite_jsonl(path: Path, rows: Iterable[dict]) -> None:
    """임시 파일에 모두 쓴 뒤 한 번에 교체한다. 중간에 실패해도 원본은 그대로 남는다."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    try:
        with temp.open("w", encoding="utf-8") as file:
            for row in rows:
                file.write(to_line(row))
    except BaseException:  # 어떤 이유로든 실패하면 임시 파일을 지우고 오류를 그대로 알린다
        temp.unlink(missing_ok=True)
        raise
    os.replace(temp, path)  # 원자적 교체: 이전 파일 또는 새 파일, 둘 중 하나만 존재


def make_id(number: int) -> str:
    """번호를 TX-000001 모양의 id로 만든다."""
    return f"TX-{number:06d}"


class TransactionRepository:
    """거래 저장소 (transactions.jsonl)."""

    def __init__(self, data_dir: Path) -> None:
        self.path = data_dir / "transactions.jsonl"

    def iter_all(self) -> Iterator[Transaction]:
        """거래를 저장된 순서대로 한 건씩 내보낸다."""
        for row in read_jsonl(self.path):
            try:
                item = Transaction(**row)  # 딕셔너리를 Transaction으로 되돌린다
            except TypeError:  # 필요한 항목이 없거나 모르는 항목이 있는 경우
                raise StorageError(
                    f"{self.path.name}에 형식이 맞지 않는 거래가 있습니다: {row}",
                    "그 줄의 항목을 고치거나 백업 파일로 되돌리세요.",
                ) from None
            yield item

    def last_number(self) -> int:
        """저장된 id 중 가장 큰 번호. 거래가 없으면 0."""
        return max((int(item.id.split("-")[1]) for item in self.iter_all()), default=0)

    def next_id(self) -> str:
        """가장 큰 번호 + 1로 새 id를 만든다."""
        return make_id(self.last_number() + 1)

    def add(self, transaction: Transaction) -> None:
        append_jsonl(self.path, asdict(transaction))

    def add_all(self, items: Iterable[Transaction]) -> None:
        """여러 거래를 한 번에 추가한다. 중간에 실패하면 한 건도 추가되지 않는다."""
        # chain: 기존 거래 뒤에 새 거래를 이어서 한 건씩 흘려보낸다
        rewrite_jsonl(self.path, (asdict(item) for item in chain(self.iter_all(), items)))

    def find(self, id_: str) -> Transaction | None:
        """id가 같은 거래를 찾는다. 없으면 None."""
        return next((item for item in self.iter_all() if item.id == id_), None)

    def replace(self, changed: Transaction) -> None:
        """id가 같은 거래만 바꿔서 파일을 다시 쓴다 (임시 파일 → 원자적 교체)."""
        rows = (asdict(changed if item.id == changed.id else item) for item in self.iter_all())
        rewrite_jsonl(self.path, rows)

    def delete(self, id_: str) -> None:
        """해당 거래만 빼고 파일을 다시 쓴다 (임시 파일 → 원자적 교체)."""
        rewrite_jsonl(self.path, (asdict(item) for item in self.iter_all() if item.id != id_))

    def change_category(self, old: str, new: str) -> None:
        """카테고리가 old인 거래를 모두 new로 바꾼다."""
        rows = (
            asdict(replace(item, category=new) if item.category == old else item)
            for item in self.iter_all()
        )
        rewrite_jsonl(self.path, rows)


class CategoryStore:
    """카테고리 저장소 (categories.jsonl)."""

    def __init__(self, data_dir: Path) -> None:
        self.path = data_dir / "categories.jsonl"

    def names(self) -> list[str]:
        return [row["name"] for row in read_jsonl(self.path)]

    def add(self, name: str) -> None:
        append_jsonl(self.path, {"name": name})

    def remove(self, name: str) -> None:
        rewrite_jsonl(self.path, [{"name": item} for item in self.names() if item != name])


class BudgetStore:
    """월 예산 저장소 (budgets.jsonl)."""

    def __init__(self, data_dir: Path) -> None:
        self.path = data_dir / "budgets.jsonl"

    def all(self) -> dict[str, int]:
        return {row["month"]: row["amount"] for row in read_jsonl(self.path)}

    def set(self, month: str, amount: int) -> None:
        """같은 달의 예산이 있으면 새 금액으로 바꾼다."""
        budgets = self.all()
        budgets[month] = amount
        rewrite_jsonl(self.path, [{"month": m, "amount": a} for m, a in budgets.items()])


class RecurringStore:
    """반복 규칙 저장소 (recurring.jsonl)."""

    def __init__(self, data_dir: Path) -> None:
        self.path = data_dir / "recurring.jsonl"

    def all(self) -> list[RecurringRule]:
        return [RecurringRule(**row) for row in read_jsonl(self.path)]

    def add(self, rule: RecurringRule) -> None:
        append_jsonl(self.path, asdict(rule))

    def save(self, rules: list[RecurringRule]) -> None:
        """규칙 전체를 다시 쓴다 (임시 파일 → 원자적 교체)."""
        rewrite_jsonl(self.path, (asdict(rule) for rule in rules))
