"""모델 계층: 거래 데이터의 모양을 정의한다."""

from dataclasses import dataclass, field


@dataclass
class Transaction:
    """거래 1건."""

    id: str        # 거래 번호 (예: TX-000001)
    type: str      # income(수입) 또는 expense(지출)
    date: str      # 날짜 (YYYY-MM-DD)
    amount: int    # 금액 (원 단위 양의 정수)
    category: str  # 카테고리 (예: food)
    memo: str = ""  # 기본값이 있으므로 생략 가능(선택 항목)
    # 리스트는 기본값으로 []를 바로 쓸 수 없어, 거래마다 새 리스트를 만들게 한다
    tags: list[str] = field(default_factory=list)


@dataclass
class SearchFilter:
    """검색 조건. None인 조건은 검사하지 않는다."""

    date_from: str | None = None
    date_to: str | None = None
    category: str | None = None
    type: str | None = None
    keyword: str | None = None
    tag: str | None = None
    month: str | None = None

    def matches(self, item: Transaction) -> bool:
        """거래가 모든 조건에 맞으면 True."""
        # 날짜는 YYYY-MM-DD라서 글자 그대로 비교해도 날짜 순서와 같다
        return (
            (self.date_from is None or item.date >= self.date_from)
            and (self.date_to is None or item.date <= self.date_to)
            and (self.category is None or item.category == self.category)
            and (self.type is None or item.type == self.type)
            and (self.keyword is None or self.keyword.lower() in item.memo.lower())
            and (self.tag is None or self.tag in item.tags)
            and (self.month is None or item.date.startswith(self.month))
        )


@dataclass
class Summary:
    """한 달 요약."""

    month: str
    count: int = 0    # 거래 건수 (0이면 데이터 없음)
    income: int = 0   # 총 수입
    expense: int = 0  # 총 지출
    by_category: dict[str, int] = field(default_factory=dict)  # 카테고리별 지출 합계
    budget: int | None = None  # 월 예산 (설정하지 않았으면 None)

    @property
    def balance(self) -> int:
        """잔액 = 총 수입 - 총 지출"""
        return self.income - self.expense

    def top_categories(self, limit: int) -> list[tuple[str, int]]:
        """지출이 큰 카테고리부터 limit개를 돌려준다."""
        return sorted(self.by_category.items(), key=lambda pair: pair[1], reverse=True)[:limit]


@dataclass
class RecurringRule:
    """매월 반복되는 내역의 규칙 (예: 월세, 월급)."""

    id: str        # 규칙 번호 (예: RC-000001)
    type: str      # income 또는 expense
    day: int       # 매월 며칠 (1~31)
    amount: int
    category: str
    memo: str = ""
