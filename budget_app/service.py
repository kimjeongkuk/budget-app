"""서비스 계층: 저장소들을 이용해 가계부의 규칙을 처리한다."""

import heapq
from collections.abc import Iterator
from dataclasses import replace
from pathlib import Path

from budget_app.csv_io import read_csv, write_csv
from budget_app.models import SearchFilter, Summary, Transaction
from budget_app.storage import BudgetStore, CategoryStore, TransactionRepository, make_id
from budget_app.validators import (
    InputError,
    parse_amount,
    parse_category,
    parse_date,
    parse_tags,
    parse_type,
)

DEFAULT_CATEGORIES = ("food", "transport", "rent", "salary", "etc")


class BudgetService:
    """가계부 기능을 모아 둔 클래스."""

    def __init__(self, data_dir: Path) -> None:
        self.data_dir = data_dir
        self.transactions = TransactionRepository(data_dir)
        self.categories = CategoryStore(data_dir)
        self.budgets = BudgetStore(data_dir)

    def initialize(self) -> bool:
        """저장 파일을 준비한다. 기본 카테고리를 새로 만들었으면 True."""
        for store in (self.transactions, self.categories, self.budgets):
            store.path.parent.mkdir(parents=True, exist_ok=True)
            store.path.touch()  # 파일이 없으면 빈 파일을 만들고, 있으면 내용은 그대로 둔다
        if self.categories.names():
            return False  # 이미 카테고리가 있으면 건드리지 않는다
        for name in DEFAULT_CATEGORIES:
            self.categories.add(name)
        return True

    def add_transaction(
        self, date: str, type_: str, category: str, amount: int, memo: str, tags: list[str]
    ) -> Transaction:
        """새 id를 붙여 거래를 저장하고, 저장한 거래를 돌려준다."""
        transaction = Transaction(
            id=self.transactions.next_id(),
            type=type_,
            date=date,
            amount=amount,
            category=category,
            memo=memo,
            tags=tags,
        )
        self.transactions.add(transaction)
        return transaction

    def list_recent(self, limit: int) -> list[Transaction]:
        """최신순으로 limit건을 돌려준다.

        nlargest는 제너레이터에서 한 건씩 받아 상위 limit건만 메모리에 남긴다.
        거래가 100만 건이어도 전체를 리스트로 만들지 않는다.
        """
        # 날짜가 같으면 나중에 등록한(id가 큰) 거래를 먼저 보여 준다
        return heapq.nlargest(
            limit, self.transactions.iter_all(), key=lambda item: (item.date, item.id)
        )

    def get_transaction(self, id_: str) -> Transaction:
        """id로 거래를 찾는다. 없으면 오류와 힌트를 낸다."""
        found = self.transactions.find(id_)
        if found is None:
            raise InputError(f"없는 데이터입니다: id={id_}", "list 명령으로 id를 확인하세요.")
        return found

    def update_transaction(self, id_: str, changes: dict[str, object]) -> Transaction:
        """changes에 담긴 항목만 바꾸고, 나머지 항목은 그대로 둔다."""
        changed = replace(self.get_transaction(id_), **changes)
        self.transactions.replace(changed)
        return changed

    def delete_transaction(self, id_: str) -> Transaction:
        """거래를 삭제하고, 삭제한 거래를 돌려준다."""
        target = self.get_transaction(id_)
        self.transactions.delete(id_)
        return target

    def iter_matching(self, condition: SearchFilter) -> Iterator[Transaction]:
        """조건에 맞는 거래만 한 건씩 내보내는 제너레이터."""
        for item in self.transactions.iter_all():
            if condition.matches(item):
                yield item

    def search(self, condition: SearchFilter) -> list[Transaction]:
        """조건에 맞는 거래를 최신순으로 돌려준다. 맞지 않는 거래는 메모리에 남기지 않는다."""
        return sorted(
            self.iter_matching(condition), key=lambda item: (item.date, item.id), reverse=True
        )

    def summarize(self, month: str) -> Summary:
        """거래를 한 건씩 읽으며 해당 월의 합계를 누적한다."""
        summary = Summary(month, budget=self.budgets.all().get(month))
        for item in self.transactions.iter_all():
            if not item.date.startswith(month):  # "2026-12-28"은 "2026-12"로 시작한다
                continue
            summary.count += 1
            if item.type == "income":
                summary.income += item.amount
            else:
                summary.expense += item.amount
                # get(..., 0): 처음 나온 카테고리는 0원에서 시작한다
                total = summary.by_category.get(item.category, 0)
                summary.by_category[item.category] = total + item.amount
        return summary

    def remove_category(self, name: str, replacement: str | None) -> int:
        """카테고리를 삭제하고, 대체 카테고리로 옮긴 거래 수를 돌려준다."""
        used = sum(1 for _ in self.iter_matching(SearchFilter(category=name)))
        if used and replacement is None:
            raise InputError(
                f"사용 중인 카테고리라 삭제할 수 없습니다: {name} ({used}건)",
                f"대체 카테고리를 지정하세요. 예: category remove {name} --replace etc",
            )
        if used and replacement is not None:
            # 거래를 먼저 옮긴다. 도중에 멈춰도 "없는 카테고리를 쓰는 거래"는 생기지 않는다
            self.transactions.change_category(name, replacement)
        self.categories.remove(name)
        return used

    def export_csv(self, path: Path, condition: SearchFilter) -> int:
        """조건에 맞는 거래를 CSV로 내보내고 건수를 돌려준다."""
        return write_csv(path, self.iter_matching(condition))

    def import_csv(self, path: Path) -> tuple[int, list[str]]:
        """CSV의 거래를 일괄 등록한다. (등록 건수, 건너뛴 이유 목록)을 돌려준다."""
        names = self.categories.names()
        first = self.transactions.last_number() + 1
        skipped: list[str] = []
        imported = 0

        def valid_items() -> Iterator[Transaction]:
            """검증을 통과한 줄만 거래로 바꿔 한 건씩 내보낸다."""
            nonlocal imported  # 바깥 함수의 변수를 이 안에서 바꾸겠다는 표시
            for line, row in read_csv(path):
                try:
                    item = Transaction(
                        id=make_id(first + imported),
                        type=parse_type(row["type"]),
                        date=parse_date(row["date"]),
                        amount=parse_amount(row["amount"]),
                        category=parse_category(row["category"], names),
                        memo=row["memo"].strip(),
                        tags=parse_tags(row["tags"]),
                    )
                except InputError as error:  # 잘못된 줄만 건너뛰고 나머지는 계속한다
                    skipped.append(f"{line}번째 줄: {error}")
                    continue
                imported += 1
                yield item

        self.transactions.add_all(valid_items())
        return imported, skipped
