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