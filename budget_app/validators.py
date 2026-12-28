"""입력 검증: 사용자가 입력한 글자를 검사하고 올바른 값으로 바꾼다."""

from datetime import datetime


class InputError(ValueError):
    """잘못된 입력. 원인(message)과 해결 힌트(hint)를 함께 담는다."""

    def __init__(self, message: str, hint: str) -> None:
        super().__init__(message)
        self.hint = hint


def parse_date(text: str) -> str:
    """YYYY-MM-DD 형식이며 실제로 있는 날짜인지 검사한다."""
    text = text.strip()  # 앞뒤 공백 제거
    try:
        parsed = datetime.strptime(text, "%Y-%m-%d")
    except ValueError:
        parsed = None
    # 2024-1-5처럼 자릿수가 모자란 날짜도 막는다 (글자 순서 = 날짜 순서가 되도록)
    if parsed is None or parsed.strftime("%Y-%m-%d") != text:
        raise InputError("날짜가 올바르지 않습니다.", "YYYY-MM-DD 형식으로 입력하세요. 예: 2024-01-15")
    return text


def parse_type(text: str) -> str:
    """income 또는 expense만 허용한다."""
    text = text.strip().lower()  # Income처럼 대문자로 써도 받아 준다
    if text not in ("income", "expense"):
        raise InputError("허용되지 않은 타입입니다.", "income(수입) 또는 expense(지출)를 입력하세요.")
    return text


def parse_amount(text: str) -> int:
    """1 이상의 정수만 허용한다."""
    text = text.strip().replace(",", "")  # 15,000처럼 쉼표를 써도 받아 준다
    # isdigit()은 숫자로만 된 글자인지 검사하므로 -500, 3.5, abc가 모두 걸린다
    if not (text.isascii() and text.isdigit()) or int(text) == 0:
        raise InputError("금액이 올바르지 않습니다.", "1 이상의 정수를 입력하세요. 예: 15000")
    return int(text)


def parse_count(text: str) -> int:
    """--limit, --top처럼 1 이상의 개수만 허용한다."""
    text = text.strip()
    if not (text.isascii() and text.isdigit()) or int(text) == 0:
        raise InputError("개수가 올바르지 않습니다.", "1 이상의 정수를 입력하세요. 예: 10")
    return int(text)


def parse_category(text: str, registered: list[str]) -> str:
    """등록된 카테고리인지 검사한다."""
    text = text.strip()
    if text not in registered:
        raise InputError(
            f"등록되지 않은 카테고리입니다: {text}",
            f"사용 가능: {', '.join(registered)} (새 카테고리는 category add로 등록)",
        )
    return text


def parse_tags(text: str) -> list[str]:
    """쉼표로 구분된 태그를 리스트로 바꾼다. 빈 칸은 버린다."""
    return [tag.strip() for tag in text.split(",") if tag.strip()]


def check_period(date_from: str | None, date_to: str | None) -> None:
    """시작일이 종료일보다 늦으면 오류를 낸다."""
    if date_from and date_to and date_from > date_to:
        raise InputError("시작일이 종료일보다 늦습니다.", "--from에는 --to보다 빠르거나 같은 날짜를 입력하세요.")


def parse_month(text: str) -> str:
    """YYYY-MM 형식이며 실제로 있는 달인지 검사한다."""
    text = text.strip()
    try:
        parse_date(f"{text}-01")  # 1일을 붙여 날짜 검사를 다시 이용한다
    except InputError:
        raise InputError("월이 올바르지 않습니다.", "YYYY-MM 형식으로 입력하세요. 예: 2024-01") from None
    return text


def parse_new_category(text: str, registered: list[str]) -> str:
    """새로 등록할 카테고리 이름을 검사한다."""
    text = text.strip()
    if not text:
        raise InputError("카테고리 이름이 비어 있습니다.", "한 글자 이상 입력하세요. 예: hobby")
    if text in registered:
        raise InputError(f"이미 있는 카테고리입니다: {text}", "category list 명령으로 목록을 확인하세요.")
    return text


def parse_day(text: str) -> int:
    """매월 반복할 날짜(1~31)를 검사한다."""
    text = text.strip()
    if not (text.isascii() and text.isdigit()) or not 1 <= int(text) <= 31:
        raise InputError("날짜가 올바르지 않습니다.", "1부터 31 사이의 정수를 입력하세요. 예: 25")
    return int(text)
