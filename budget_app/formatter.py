"""출력 형식: 데이터를 화면에 보여 줄 글자로 바꾼다."""

from budget_app.models import Transaction


def format_transaction(item: Transaction) -> str:
    """거래 1건을 한 줄로 만든다. <7은 7칸 왼쪽 정렬, >12,는 12칸 오른쪽 정렬 + 천 단위 쉼표."""
    tags = " ".join(f"#{tag}" for tag in item.tags)
    line = f"{item.id} | {item.date} | {item.type:<7} | {item.category:<10} | {item.amount:>12,} | {item.memo}"
    return f"{line} {tags}".rstrip()
