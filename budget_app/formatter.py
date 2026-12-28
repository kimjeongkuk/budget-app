"""출력 형식: 데이터를 화면에 보여 줄 글자로 바꾼다."""

from budget_app.models import Summary, Transaction


def format_transaction(item: Transaction) -> str:
    """거래 1건을 한 줄로 만든다. <7은 7칸 왼쪽 정렬, >12,는 12칸 오른쪽 정렬 + 천 단위 쉼표."""
    tags = " ".join(f"#{tag}" for tag in item.tags)
    line = f"{item.id} | {item.date} | {item.type:<7} | {item.category:<10} | {item.amount:>12,} | {item.memo}"
    return f"{line} {tags}".rstrip()


def format_summary(summary: Summary, top: int) -> str:
    """월별 요약을 여러 줄의 글자로 만든다."""
    lines = [
        f"[{summary.month} 요약]",
        f"총 수입: {summary.income:>12,}원",
        f"총 지출: {summary.expense:>12,}원",
        f"잔액:    {summary.balance:>12,}원",
    ]
    if summary.budget is not None:
        usage = summary.expense / summary.budget * 100  # 예산은 1원 이상이라 0으로 나눌 일이 없다
        lines.append(f"예산:    {summary.budget:>12,}원 (사용률 {usage:.1f}%)")
        if summary.expense > summary.budget:
            lines.append(f"[경고] 예산을 {summary.expense - summary.budget:,}원 초과했습니다!")
    lines += ["", f"지출 TOP {top}"]
    for rank, (name, amount) in enumerate(summary.top_categories(top), start=1):
        lines.append(f"{rank}) {name:<10} {amount:>12,}원")
    if not summary.by_category:
        lines.append("지출 내역이 없습니다.")
    return "\n".join(lines)
