"""출력 형식: 데이터를 화면에 보여 줄 글자로 바꾼다."""

import unicodedata

from budget_app.models import RecurringRule, Summary, Transaction


def display_width(text: str) -> int:
    """화면에서 차지하는 칸 수. 한글처럼 넓은 글자는 2칸으로 센다."""
    # east_asian_width가 W(Wide) 또는 F(Fullwidth)이면 넓은 글자다
    return sum(2 if unicodedata.east_asian_width(char) in "WF" else 1 for char in text)


def pad(text: str, width: int, right: bool = False) -> str:
    """화면 칸 수를 기준으로 공백을 채운다. right=True면 오른쪽 정렬."""
    space = " " * (width - display_width(text))
    return space + text if right else text + space


def format_table(headers: list[str], rows: list[list[str]], right: set[int]) -> str:
    """열마다 가장 긴 글자에 폭을 맞춘 표를 만든다. right는 오른쪽 정렬할 열 번호."""
    lines = [headers, *rows]
    # zip(*lines): 줄 단위 데이터를 열 단위로 바꿔 열마다 최대 폭을 구한다
    widths = [max(display_width(cell) for cell in column) for column in zip(*lines)]
    result = [
        " | ".join(pad(cell, widths[i], i in right) for i, cell in enumerate(line)).rstrip()
        for line in lines
    ]
    result.insert(1, "-+-".join("-" * width for width in widths))  # 제목 아래 구분선
    return "\n".join(result)


def format_transactions(items: list[Transaction]) -> str:
    """거래 목록을 표로 만든다."""
    rows = [
        [
            item.id,
            item.date,
            item.type,
            item.category,
            f"{item.amount:,}",
            item.memo,
            " ".join(f"#{tag}" for tag in item.tags),
        ]
        for item in items
    ]
    return format_table(["id", "날짜", "타입", "카테고리", "금액", "메모", "태그"], rows, right={4})


def format_budgets(budgets: dict[str, int]) -> str:
    """월 예산을 최근 달부터 표로 만든다."""
    rows = [[month, f"{budgets[month]:,}"] for month in sorted(budgets, reverse=True)]
    return format_table(["월", "예산"], rows, right={1})


def format_summary(summary: Summary, top: int) -> str:
    """월별 요약을 여러 줄의 글자로 만든다."""

    def money(label: str, amount: int) -> str:
        return f"{pad(label, 8)} {amount:>12,}원"

    lines = [
        f"[{summary.month} 요약]",
        money("총 수입:", summary.income),
        money("총 지출:", summary.expense),
        money("잔액:", summary.balance),
    ]
    if summary.budget is not None:
        usage = summary.expense / summary.budget * 100  # 예산은 1원 이상이라 0으로 나눌 일이 없다
        lines.append(f"{money('예산:', summary.budget)} (사용률 {usage:.1f}%)")
        if summary.expense > summary.budget:
            lines.append(f"[경고] 예산을 {summary.expense - summary.budget:,}원 초과했습니다!")
    lines += ["", f"지출 TOP {top}"]
    ranking = summary.top_categories(top)
    if ranking:
        rows = [[f"{rank})", name, f"{amount:,}"] for rank, (name, amount) in enumerate(ranking, 1)]
        lines.append(format_table(["순위", "카테고리", "금액"], rows, right={2}))
    else:
        lines.append("지출 내역이 없습니다.")
    return "\n".join(lines)


def format_rules(rules: list[RecurringRule]) -> str:
    """반복 규칙을 표로 만든다."""
    rows = [
        [rule.id, f"{rule.day}일", rule.type, rule.category, f"{rule.amount:,}", rule.memo]
        for rule in rules
    ]
    return format_table(["id", "매월", "타입", "카테고리", "금액", "메모"], rows, right={1, 4})
