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
        )
