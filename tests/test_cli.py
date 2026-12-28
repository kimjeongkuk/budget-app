"""CLI 시험: 프로그램을 실제로 실행해 종료 코드와 화면 출력을 확인한다."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COMMANDS = (
    "add", "list", "search", "summary", "budget", "category", "update", "delete", "import", "export",
    "recurring", "backup", "restore",
)


class CliTest(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.data_dir = Path(folder.name)

    def run_app(self, *args: str) -> tuple[int, str]:
        """명령을 실행하고 (종료 코드, 화면에 나온 글자)를 돌려준다."""
        result = subprocess.run(
            [sys.executable, "-m", "budget_app", "--data-dir", str(self.data_dir), *args],
            cwd=ROOT,
            env={**os.environ, "PYTHONIOENCODING": "utf-8"},
            stdin=subprocess.DEVNULL,
            capture_output=True,
            encoding="utf-8",
        )
        return result.returncode, result.stdout + result.stderr

    def test_모든_명령에_도움말이_있다(self) -> None:
        for command in COMMANDS:
            code, text = self.run_app(command, "--help")
            self.assertEqual(code, 0, command)
            self.assertIn("usage:", text)

    def test_정상은_0_오류는_0이_아닌_코드로_끝난다(self) -> None:
        self.assertEqual(self.run_app("list")[0], 0)
        self.assertEqual(self.run_app("delete", "--id", "TX-999999")[0], 1)
        self.assertEqual(self.run_app("delete")[0], 2)
        self.assertEqual(self.run_app("nothing")[0], 2)

    def test_오류는_원인과_힌트로_나온다(self) -> None:
        self.run_app("list")
        (self.data_dir / "transactions.jsonl").write_text('{"id": "TX-000001"}\n', encoding="utf-8")
        for args in (("list",), ("nothing",), ("delete",), ("list", "--limt", "3"), ("list", "--limit")):
            code, text = self.run_app(*args)
            self.assertNotEqual(code, 0)
            self.assertIn("[오류]", text)
            self.assertIn("[힌트]", text)
            self.assertNotIn("Traceback", text)

    def test_옵션은_하이픈_하나와_둘을_모두_받는다(self) -> None:
        for command in COMMANDS:
            self.assertEqual(self.run_app(command, "-help"), self.run_app(command, "--help"))
        self.run_app("import", "-from", "samples/import_sample.csv")
        pairs = (
            ("list", "limit", "2"),
            ("search", "from", "2026-11-05"),
            ("search", "to", "2026-11-05"),
            ("search", "category", "food"),
            ("search", "type", "income"),
            ("search", "tag", "bus"),
            ("summary", "month", "2026-11"),
        )
        for command, name, value in pairs:
            code, text = self.run_app(command, f"-{name}", value)
            self.assertEqual(code, 0, name)
            self.assertEqual((code, text), self.run_app(command, f"--{name}", value))
        self.assertEqual(self.run_app("delete", "-id", "TX-000001")[0], 0)


if __name__ == "__main__":
    unittest.main()
