"""CLI 계층: 사용자가 입력한 명령과 옵션을 해석한다."""

import argparse
import re
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any, NoReturn, TypeVar

from budget_app.backup import create_backup, restore_backup
from budget_app.decorators import Handler, handle_errors, log_execution
from budget_app.formatter import (
    format_budgets,
    format_rules,
    format_summary,
    format_transactions,
)
from budget_app.models import SearchFilter
from budget_app.service import DEFAULT_CATEGORIES, BudgetService
from budget_app.validators import (
    InputError,
    check_period,
    parse_amount,
    parse_category,
    parse_count,
    parse_date,
    parse_day,
    parse_month,
    parse_new_category,
    parse_tags,
    parse_type,
)

T = TypeVar("T")  # "검증 함수가 돌려주는 타입"을 그대로 표시하기 위한 자리


class KoreanParser(argparse.ArgumentParser):
    """옵션을 -와 -- 두 표기로 받고, 잘못 입력하면 원인과 힌트를 한국어로 보여 준다."""

    # argparse의 영어 오류에서 찾을 모양과 바꿀 한국어
    MESSAGES = (
        (r"the following arguments are required: (.+)", "필요한 항목이 없습니다: {}"),
        (r"invalid choice: '(.*?)'", "없는 명령입니다: {}"),
        (r"unrecognized arguments: (.+)", "알 수 없는 옵션입니다: {}"),
        (r"argument (.+): expected one argument", "값이 빠졌습니다: {}"),
    )

    def add_argument(self, *names: str, **options: Any) -> argparse.Action:
        """--limit을 등록하면 -limit도 함께 등록해, 두 표기를 모두 받는다."""
        single = tuple(name[1:] for name in names if name.startswith("--"))
        return super().add_argument(*names, *single, **options)

    def error(self, message: str) -> NoReturn:
        # 오류에는 대표 표기만 보여 준다 (--id/-id → --id)
        message = re.sub(r"(--[\w-]+)/-[\w-]+", r"\1", message)
        for pattern, korean in self.MESSAGES:
            found = re.search(pattern, message)
            if found:
                message = korean.format(found.group(1))
                break
        print(f"[오류] {message}")
        print(f"[힌트] 사용 방법 보기: {self.prog} --help")
        sys.exit(2)  # 2: 명령을 잘못 입력했을 때 쓰는 관례적인 종료 코드


def build_parser() -> argparse.ArgumentParser:
    """사용할 수 있는 명령과 옵션을 등록한다."""
    parser = KoreanParser(
        prog="python -m budget_app",
        description="나만의 용돈 기입장",
    )
    # 모든 명령에 공통인 옵션: 데이터 저장 폴더
    parser.add_argument("--data-dir", default="data", help="저장 폴더 (기본값: data)")

    # add, list 같은 하위 명령을 등록할 자리. required=True: 명령을 꼭 입력해야 함
    commands = parser.add_subparsers(dest="command", metavar="<command>", required=True)

    # add: 날짜, 금액 등은 실행 후 대화형으로 묻기 때문에 옵션이 없다
    commands.add_parser("add", help="거래 추가 (대화형)")

    # list: 숫자인지는 parse_count가 검사해 한국어 오류와 힌트를 보여 준다
    list_parser = commands.add_parser("list", help="거래 목록 (최신순)")
    list_parser.add_argument("--limit", default="10", help="출력할 건수 (기본값: 10)")

    # search: 입력한 조건을 모두 만족하는 거래만 찾는다
    search_parser = commands.add_parser("search", help="거래 검색 (최신순)")
    # from은 파이썬 예약어라 args.from으로 쓸 수 없어 dest로 다른 이름을 준다
    search_parser.add_argument("--from", dest="date_from", help="시작일 (YYYY-MM-DD)")
    search_parser.add_argument("--to", dest="date_to", help="종료일 (YYYY-MM-DD)")
    search_parser.add_argument("--category", help="카테고리")
    search_parser.add_argument("--type", help="타입 (income/expense)")
    search_parser.add_argument("-q", "--query", help="메모에 포함된 글자")
    search_parser.add_argument("--tag", help="태그")

    # summary: 월은 필수, TOP 개수는 선택
    summary_parser = commands.add_parser("summary", help="월별 요약")
    summary_parser.add_argument("--month", required=True, help="요약할 월 (YYYY-MM)")
    summary_parser.add_argument("--top", default="5", help="지출 상위 카테고리 수 (기본값: 5)")

    # budget: set, list 두 가지 하위 명령을 한 번 더 나눈다
    budget_parser = commands.add_parser("budget", help="월 예산 설정과 조회")
    budget_actions = budget_parser.add_subparsers(dest="action", metavar="<action>", required=True)
    budget_set = budget_actions.add_parser("set", help="월 예산 설정")
    budget_set.add_argument("--month", required=True, help="예산을 정할 월 (YYYY-MM)")
    budget_set.add_argument("--amount", required=True, help="예산 금액")
    budget_actions.add_parser("list", help="설정한 예산 조회")

    # category: 이름을 생략하면(nargs="?") 실행 후 대화형으로 묻는다
    category_parser = commands.add_parser("category", help="카테고리 관리")
    category_actions = category_parser.add_subparsers(
        dest="action", metavar="<action>", required=True
    )
    category_add = category_actions.add_parser("add", help="카테고리 추가")
    category_add.add_argument("name", nargs="?", help="카테고리 이름 (생략하면 입력받음)")
    category_actions.add_parser("list", help="카테고리 목록")
    category_remove = category_actions.add_parser("remove", help="카테고리 삭제")
    category_remove.add_argument("name", help="삭제할 카테고리 이름")
    category_remove.add_argument("--replace", help="사용 중인 거래를 옮길 대체 카테고리")

    # export: --month, --from, --to 중 하나 이상은 run_export에서 확인한다
    export_parser = commands.add_parser("export", help="CSV로 내보내기")
    export_parser.add_argument("--out", required=True, help="저장할 CSV 파일")
    export_parser.add_argument("--month", help="내보낼 월 (YYYY-MM)")
    export_parser.add_argument("--from", dest="date_from", help="시작일 (YYYY-MM-DD)")
    export_parser.add_argument("--to", dest="date_to", help="종료일 (YYYY-MM-DD)")

    import_parser = commands.add_parser("import", help="CSV에서 가져오기")
    import_parser.add_argument("--from", dest="source", required=True, help="가져올 CSV 파일")

    commands.add_parser("backup", help="데이터 백업")
    restore_parser = commands.add_parser("restore", help="백업으로 되돌리기")
    restore_parser.add_argument("--from", dest="source", required=True, help="백업 ZIP 파일")

    # recurring: 규칙을 등록해 두고, apply로 특정 월의 거래를 만든다
    recurring_parser = commands.add_parser("recurring", help="반복 내역 관리")
    recurring_actions = recurring_parser.add_subparsers(
        dest="action", metavar="<action>", required=True
    )
    recurring_actions.add_parser("add", help="반복 규칙 추가 (대화형)")
    recurring_actions.add_parser("list", help="반복 규칙 목록")
    recurring_remove = recurring_actions.add_parser("remove", help="반복 규칙 삭제")
    recurring_remove.add_argument("--id", required=True, help="삭제할 규칙 id")
    recurring_apply = recurring_actions.add_parser("apply", help="특정 월의 거래 자동 생성")
    recurring_apply.add_argument("--month", required=True, help="거래를 만들 월 (YYYY-MM)")

    # update: 옵션 방식. 입력한 옵션의 항목만 바꾼다 (입력하지 않으면 None)
    update_parser = commands.add_parser("update", help="거래 수정 (옵션 방식)")
    update_parser.add_argument("--id", required=True, help="수정할 거래 id")
    update_parser.add_argument("--date", help="새 날짜 (YYYY-MM-DD)")
    update_parser.add_argument("--type", help="새 타입 (income/expense)")
    update_parser.add_argument("--category", help="새 카테고리")
    update_parser.add_argument("--amount", help="새 금액")
    update_parser.add_argument("--memo", help="새 메모")
    update_parser.add_argument("--tags", help="새 태그 (쉼표로 구분)")

    # delete: 어떤 거래를 지울지 알아야 하므로 --id 는 필수
    delete_parser = commands.add_parser("delete", help="거래 삭제")
    delete_parser.add_argument("--id", required=True, help="삭제할 거래 id")

    return parser


def ask(label: str, parse: Callable[[str], T]) -> T:
    """올바른 값을 입력할 때까지 다시 묻는다. parse에는 검증 함수를 넣는다."""
    while True:
        try:
            return parse(input(f"{label}: "))
        except InputError as error:
            print(f"[오류] {error}")
            print(f"[힌트] {error.hint}")


def run_add(service: BudgetService, args: argparse.Namespace) -> int:
    """거래 정보를 차례로 입력받아 저장한다."""
    names = service.categories.names()
    date = ask("날짜(YYYY-MM-DD)", parse_date)
    type_ = ask("타입(income/expense)", parse_type)
    # lambda: 등록된 목록(names)을 함께 넘겨 검증하기 위한 짧은 함수
    category = ask(f"카테고리({'/'.join(names)})", lambda text: parse_category(text, names))
    amount = ask("금액(1 이상의 정수)", parse_amount)
    memo = input("메모(없으면 엔터): ").strip()
    tags = ask("태그(쉼표로 구분, 없으면 엔터)", parse_tags)

    saved = service.add_transaction(date, type_, category, amount, memo, tags)
    print(f"[저장 완료] id={saved.id}")
    return 0


def run_list(service: BudgetService, args: argparse.Namespace) -> int:
    """거래를 최신순으로 출력한다."""
    items = service.list_recent(parse_count(args.limit))
    if not items:
        print("[안내] 등록된 거래가 없습니다. add 명령으로 추가하세요.")
        return 0
    print(format_transactions(items))
    return 0


def optional(text: str | None, parse: Callable[[str], T]) -> T | None:
    """옵션을 입력했을 때만 검증한다. 입력하지 않았으면 None."""
    return None if text is None else parse(text)


def run_search(service: BudgetService, args: argparse.Namespace) -> int:
    """조건에 맞는 거래를 최신순으로 출력한다."""
    names = service.categories.names()
    condition = SearchFilter(
        date_from=optional(args.date_from, parse_date),
        date_to=optional(args.date_to, parse_date),
        category=optional(args.category, lambda text: parse_category(text, names)),
        type=optional(args.type, parse_type),
        keyword=args.query,
        tag=args.tag,
    )
    check_period(condition.date_from, condition.date_to)
    items = service.search(condition)
    if items:
        print(format_transactions(items))
    print(f"[검색 결과] {len(items)}건")
    return 0


def run_summary(service: BudgetService, args: argparse.Namespace) -> int:
    """월별 요약을 출력한다."""
    month = parse_month(args.month)
    top = parse_count(args.top)
    summary = service.summarize(month)
    if summary.count == 0:
        print(f"[안내] {month}: 데이터 없음")
        return 0
    print(format_summary(summary, top))
    return 0


def run_budget(service: BudgetService, args: argparse.Namespace) -> int:
    """월 예산을 저장하거나 보여 준다."""
    if args.action == "set":
        month = parse_month(args.month)
        amount = parse_amount(args.amount)
        service.budgets.set(month, amount)
        print(f"[저장 완료] {month} 예산 {amount:,}원")
        return 0
    budgets = service.budgets.all()
    if not budgets:
        print("[안내] 설정된 예산이 없습니다. budget set 명령으로 설정하세요.")
        return 0
    print(format_budgets(budgets))
    return 0


def run_category(service: BudgetService, args: argparse.Namespace) -> int:
    """카테고리를 추가하거나 보여 주거나 삭제한다."""
    names = service.categories.names()
    if args.action == "list":
        for name in names:
            print(f"- {name}")
        return 0
    if args.action == "add":
        if args.name is None:
            name = ask("카테고리명", lambda text: parse_new_category(text, names))
        else:
            name = parse_new_category(args.name, names)
        service.categories.add(name)
        print(f"[저장 완료] category={name}")
        return 0
    # remove: 대체 카테고리는 삭제할 이름을 뺀 나머지 중에서 골라야 한다
    name = parse_category(args.name, names)
    others = [item for item in names if item != name]
    replacement = optional(args.replace, lambda text: parse_category(text, others))
    moved, moved_rules = service.remove_category(name, replacement)
    if moved or moved_rules:
        print(f"[이동 완료] 거래 {moved}건, 반복 규칙 {moved_rules}건: {name} → {replacement}")
    print(f"[삭제 완료] category={name}")
    return 0


def run_export(service: BudgetService, args: argparse.Namespace) -> int:
    """기간 조건에 맞는 거래를 CSV로 저장한다."""
    condition = SearchFilter(
        month=optional(args.month, parse_month),
        date_from=optional(args.date_from, parse_date),
        date_to=optional(args.date_to, parse_date),
    )
    if condition == SearchFilter():  # 아무 조건도 없는 상태와 같으면
        raise InputError("내보낼 기간이 없습니다.", "--month YYYY-MM 또는 --from/--to를 입력하세요.")
    check_period(condition.date_from, condition.date_to)
    count = service.export_csv(Path(args.out), condition)
    print(f"[완료] {args.out} ({count} records)")
    return 0


def run_import(service: BudgetService, args: argparse.Namespace) -> int:
    """CSV의 거래를 일괄 등록하고, 건너뛴 줄은 이유를 보여 준다."""
    imported, skipped = service.import_csv(Path(args.source))
    for reason in skipped:
        print(f"[건너뜀] {reason}")
    print(f"[완료] imported={imported}, skipped={len(skipped)}")
    return 0


def run_backup(service: BudgetService, args: argparse.Namespace) -> int:
    """날짜와 시간이 붙은 백업 파일을 만든다."""
    print(f"[백업 완료] {create_backup(service.data_dir)}")
    return 0


def run_restore(service: BudgetService, args: argparse.Namespace) -> int:
    """백업 파일로 데이터를 되돌린다."""
    before = restore_backup(service.data_dir, Path(args.source))
    if before is not None:
        print(f"[자동 백업] 되돌리기 직전 상태: {before}")
    print(f"[복원 완료] {args.source}")
    return 0


def run_recurring(service: BudgetService, args: argparse.Namespace) -> int:
    """반복 규칙을 관리하고, 규칙대로 거래를 만든다."""
    if args.action == "add":
        names = service.categories.names()
        type_ = ask("타입(income/expense)", parse_type)
        category = ask(f"카테고리({'/'.join(names)})", lambda text: parse_category(text, names))
        amount = ask("금액(1 이상의 정수)", parse_amount)
        day = ask("매월 며칠(1~31)", parse_day)
        memo = input("메모(없으면 엔터): ").strip()
        rule = service.add_rule(type_, day, amount, category, memo)
        print(f"[저장 완료] id={rule.id}")
    elif args.action == "list":
        rules = service.recurring.all()
        print(format_rules(rules) if rules else "[안내] 등록된 반복 규칙이 없습니다.")
    elif args.action == "remove":
        service.remove_rule(args.id)
        print(f"[삭제 완료] id={args.id}")
    else:  # apply
        month = parse_month(args.month)
        created, skipped = service.apply_rules(month)
        if created:
            print(format_transactions(created))
        print(f"[완료] {month}: 생성 {len(created)}건, 이미 생성되어 건너뜀 {skipped}건")
    return 0


def run_update(service: BudgetService, args: argparse.Namespace) -> int:
    """입력한 옵션만 검증해 거래를 수정한다."""
    names = service.categories.names()
    parsers: dict[str, Callable[[str], object]] = {
        "date": parse_date,
        "type": parse_type,
        "category": lambda text: parse_category(text, names),
        "amount": parse_amount,
        "memo": str.strip,
        "tags": parse_tags,
    }
    changes: dict[str, object] = {}
    for name, parse in parsers.items():
        text = getattr(args, name)  # 예: name이 "date"면 args.date
        if text is not None:
            changes[name] = parse(text)
    if not changes:
        raise InputError("수정할 항목이 없습니다.", "예: update --id TX-000001 --amount 13000")
    changed = service.update_transaction(args.id, changes)
    print("[수정 완료]")
    print(format_transactions([changed]))
    return 0


def run_delete(service: BudgetService, args: argparse.Namespace) -> int:
    """거래 1건을 삭제한다."""
    deleted = service.delete_transaction(args.id)
    print("[삭제 완료]")
    print(format_transactions([deleted]))
    return 0


# 명령 이름과 실행할 함수를 짝지은 표. 새 명령은 여기에 한 줄만 추가하면 된다
HANDLERS: dict[str, Handler] = {
    "add": run_add,
    "list": run_list,
    "search": run_search,
    "summary": run_summary,
    "budget": run_budget,
    "category": run_category,
    "update": run_update,
    "delete": run_delete,
    "import": run_import,
    "export": run_export,
    "recurring": run_recurring,
    "backup": run_backup,
    "restore": run_restore,
}


@log_execution  # 바깥쪽: 오류로 끝난 실행도 종료 코드와 함께 기록한다
@handle_errors  # 안쪽: 오류를 안내 문구와 종료 코드 1로 바꾼다
def run_command(service: BudgetService, args: argparse.Namespace) -> int:
    """저장 파일을 준비하고, 입력한 명령에 맞는 함수를 실행한다."""
    # 백업과 복원은 파일이 손상된 상태에서도 되어야 하므로 준비 과정을 건너뛴다
    if args.command not in ("backup", "restore") and service.initialize():
        print(f"[초기화] 기본 카테고리를 만들었습니다: {', '.join(DEFAULT_CATEGORIES)}")
    return HANDLERS[args.command](service, args)


def main() -> int:
    """명령을 해석해 실행하고 종료 코드를 돌려준다."""
    args = build_parser().parse_args()
    return run_command(BudgetService(Path(args.data_dir)), args)
