"""데코레이터: 여러 명령에 공통으로 필요한 기능을 함수 바깥에서 덧씌운다."""

import argparse
import time
import traceback
from collections.abc import Callable
from datetime import datetime
from functools import wraps

from budget_app.service import BudgetService
from budget_app.storage import StorageError
from budget_app.validators import InputError

# 명령 함수의 약속: (서비스, 입력한 옵션)을 받아 종료 코드를 돌려준다
Handler = Callable[[BudgetService, argparse.Namespace], int]


def handle_errors(func: Handler) -> Handler:
    """오류가 나면 원인과 힌트를 출력하고 종료 코드 1을 돌려준다."""

    @wraps(func)  # 덧씌워도 원래 함수의 이름과 설명을 유지한다
    def wrapper(service: BudgetService, args: argparse.Namespace) -> int:
        try:
            return func(service, args)  # 원래 함수 실행
        except (InputError, StorageError) as error:
            print(f"[오류] {error}")
            print(f"[힌트] {error.hint}")
        except (KeyboardInterrupt, EOFError):  # 입력 도중 Ctrl+C 등으로 중단한 경우
            print("\n[취소] 저장하지 않고 종료합니다.")
        except OSError as error:  # 권한이 없거나 다른 프로그램이 쓰는 파일
            print(f"[오류] 파일을 읽거나 쓸 수 없습니다: {error.filename}")
            print("[힌트] 폴더 권한과, 다른 프로그램에서 열려 있지 않은지 확인하세요.")
        except Exception as error:  # 마지막 안전망: 미처 예상하지 못한 오류
            print(f"[오류] 예상하지 못한 문제가 발생했습니다: {type(error).__name__}")
            print(f"[힌트] 자세한 내용은 {service.data_dir / 'error.log'} 파일을 확인하세요.")
            # 스택트레이스는 화면에 보이지 않고, 원인을 찾을 수 있게 파일에만 남긴다
            with (service.data_dir / "error.log").open("a", encoding="utf-8") as file:
                file.write(f"{datetime.now():%Y-%m-%d %H:%M:%S}\n{traceback.format_exc()}\n")
        return 1

    return wrapper


def log_execution(func: Handler) -> Handler:
    """실행 시각, 명령, 종료 코드, 걸린 시간을 저장 폴더의 app.log에 남긴다."""

    @wraps(func)
    def wrapper(service: BudgetService, args: argparse.Namespace) -> int:
        started = datetime.now()
        begin = time.perf_counter()  # 짧은 시간을 재는 데 알맞은 정밀 시계
        code = func(service, args)
        elapsed_ms = (time.perf_counter() - begin) * 1000
        line = f"{started:%Y-%m-%d %H:%M:%S} | {args.command:<8} | exit={code} | {elapsed_ms:.1f}ms\n"
        try:
            with (service.data_dir / "app.log").open("a", encoding="utf-8") as file:
                file.write(line)
        except OSError:
            pass  # 로그를 못 남겨도 가계부 명령의 결과는 바꾸지 않는다
        return code

    return wrapper
