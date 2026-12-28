"""서비스 계층: 저장소들을 이용해 가계부의 규칙을 처리한다."""

import heapq
from pathlib import Path

from budget_app.models import Transaction
from budget_app.storage import BudgetStore, CategoryStore, TransactionRepository

DEFAULT_CATEGORIES = ("food", "transport", "rent", "salary", "etc")


class BudgetService:
    """가계부 기능을 모아 둔 클래스."""

    def __init__(self, data_dir: Path) -> None:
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
