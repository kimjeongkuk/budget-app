"""데코레이터 시험: 오류 처리와 실행 기록이 제대로 덧씌워지는지 확인한다."""

import argparse
import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from budget_app.decorators import handle_errors, log_execution
from budget_app.service import BudgetService
from budget_app.validators import InputError


@log_execution
@handle_errors
def success(service: BudgetService, args: argparse.Namespace) -> int:
    return 0


@log_execution
@handle_errors
def failure(service: BudgetService, args: argparse.Namespace) -> int:
    raise InputError("원인", "해결 방법")


@handle_errors
def unexpected(service: BudgetService, args: argparse.Namespace) -> int:
    raise RuntimeError("내부 문제")


class DecoratorTest(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.service = BudgetService(Path(folder.name))
        self.args = argparse.Namespace(command="test")

    def test_오류를_안내_문구와_종료_코드로_바꾼다(self) -> None:
        screen = io.StringIO()
        with contextlib.redirect_stdout(screen):  # 화면 출력을 가로채 확인한다
            code = failure(self.service, self.args)
        self.assertEqual(code, 1)
        self.assertEqual(screen.getvalue(), "[오류] 원인\n[힌트] 해결 방법\n")

    def test_성공과_실패를_모두_기록한다(self) -> None:
        success(self.service, self.args)
        with contextlib.redirect_stdout(io.StringIO()):
            failure(self.service, self.args)
        lines = (self.service.data_dir / "app.log").read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 2)
        self.assertIn("exit=0", lines[0])
        self.assertIn("exit=1", lines[1])

    def test_원래_함수의_이름을_유지한다(self) -> None:
        self.assertEqual(success.__name__, "success")

    def test_예상하지_못한_오류도_스택트레이스를_보이지_않는다(self) -> None:
        screen = io.StringIO()
        with contextlib.redirect_stdout(screen):
            code = unexpected(self.service, self.args)
        self.assertEqual(code, 1)
        self.assertNotIn("Traceback", screen.getvalue())
        log = (self.service.data_dir / "error.log").read_text(encoding="utf-8")
        self.assertIn("Traceback", log)


if __name__ == "__main__":
    unittest.main()
