"""CLI 계층: 사용자가 입력한 명령과 옵션을 해석한다."""

import argparse
from pathlib import Path

from budget_app.service import DEFAULT_CATEGORIES, BudgetService


def build_parser() -> argparse.ArgumentParser:
    """사용할 수 있는 명령과 옵션을 등록한다."""
    parser = argparse.ArgumentParser(
        prog="python -m budget_app",
        description="나만의 용돈 기입장",
    )
    # 모든 명령에 공통인 옵션: 데이터 저장 폴더
    parser.add_argument("--data-dir", default="data", help="저장 폴더 (기본값: data)")

    # add, list 같은 하위 명령을 등록할 자리. required=True: 명령을 꼭 입력해야 함
    commands = parser.add_subparsers(dest="command", metavar="<command>", required=True)

    # add: 날짜, 금액 등은 실행 후 대화형으로 묻기 때문에 옵션이 없다
    commands.add_parser("add", help="거래 추가 (대화형)")

    # list: type=int 이므로 숫자가 아닌 값은 argparse가 막아 준다
    list_parser = commands.add_parser("list", help="거래 목록 (최신순)")
    list_parser.add_argument("--limit", type=int, default=10, help="출력할 건수 (기본값: 10)")

    # delete: 어떤 거래를 지울지 알아야 하므로 --id 는 필수
    delete_parser = commands.add_parser("delete", help="거래 삭제")
    delete_parser.add_argument("--id", required=True, help="삭제할 거래 id")

    return parser


def main() -> int:
    """명령을 해석하고 종료 코드를 돌려준다."""
    args = build_parser().parse_args()
    service = BudgetService(Path(args.data_dir))
    if service.initialize():
        print(f"[초기화] 기본 카테고리를 만들었습니다: {', '.join(DEFAULT_CATEGORIES)}")
    print(f"[준비 중] {args.command} 명령은 아직 구현되지 않았습니다.")
    return 1  # 아직 기능이 없으므로 정상(0)으로 처리하지 않는다