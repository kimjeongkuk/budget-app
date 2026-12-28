"""CSV 입출력: 고정된 스키마로 CSV 파일을 읽고 쓴다."""

import csv
from collections.abc import Iterable, Iterator
from pathlib import Path

from budget_app.models import Transaction
from budget_app.validators import InputError

REQUIRED = ("date", "type", "category", "amount")
COLUMNS = (*REQUIRED, "memo", "tags")


def read_csv(path: Path) -> Iterator[tuple[int, dict[str, str]]]:
    """CSV를 한 줄씩 읽어 (줄 번호, 내용)을 내보내는 제너레이터."""
    try:
        # utf-8-sig: 엑셀이 파일 앞에 붙이는 표시(BOM)가 있어도 없어도 읽는다
        with path.open(encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file)
            missing = [name for name in REQUIRED if name not in (reader.fieldnames or [])]
            if missing:
                raise InputError(
                    f"CSV에 필수 열이 없습니다: {', '.join(missing)}",
                    f"첫 줄을 다음처럼 쓰세요: {','.join(COLUMNS)}",
                )
            for row in reader:
                # 비어 있거나 없는 칸은 빈 글자로 통일한다
                yield reader.line_num, {name: row.get(name) or "" for name in COLUMNS}
    except FileNotFoundError:
        raise InputError(f"파일을 찾을 수 없습니다: {path}", "파일 이름과 위치를 확인하세요.") from None
    except UnicodeDecodeError:
        raise InputError(
            "UTF-8 형식의 CSV가 아닙니다.", "엑셀에서 'CSV UTF-8(쉼표로 분리)'로 다시 저장하세요."
        ) from None


def write_csv(path: Path, items: Iterable[Transaction]) -> int:
    """거래를 한 건씩 CSV로 쓰고, 쓴 건수를 돌려준다."""
    if path.suffix.lower() != ".csv":  # 실수로 다른 파일을 덮어쓰지 않도록 막는다
        raise InputError(f"CSV 파일 이름이 아닙니다: {path}", "파일 이름을 .csv로 끝내세요. 예: export.csv")
    count = 0
    try:
        # newline="": csv 모듈이 줄바꿈을 직접 처리하므로 윈도우에서 빈 줄이 생기지 않는다
        with path.open("w", encoding="utf-8", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(COLUMNS)
            for item in items:
                writer.writerow(
                    [item.date, item.type, item.category, item.amount, item.memo, ",".join(item.tags)]
                )
                count += 1
    except OSError:
        raise InputError(
            f"파일을 저장할 수 없습니다: {path}", "폴더가 있는지, 엑셀에서 열려 있지 않은지 확인하세요."
        ) from None
    return count
