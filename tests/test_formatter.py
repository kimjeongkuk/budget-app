"""출력 형식 시험: 한글이 섞여도 열이 맞는지 확인한다."""

import unittest

from budget_app.formatter import display_width, format_table, pad


class FormatterTest(unittest.TestCase):
    def test_한글은_두_칸으로_센다(self) -> None:
        self.assertEqual(display_width("food"), 4)
        self.assertEqual(display_width("경조사"), 6)

    def test_한글과_영어를_같은_폭으로_채운다(self) -> None:
        self.assertEqual(pad("경조사", 8), "경조사  ")
        self.assertEqual(pad("food", 8, right=True), "    food")

    def test_표의_세로줄_위치가_모든_줄에서_같다(self) -> None:
        table = format_table(["이름", "금액"], [["food", "10"], ["경조사", "50,000"]], right={1})
        lines = table.splitlines()
        positions = {
            display_width(line[: line.index("|")]) for line in lines if "|" in line
        }
        self.assertEqual(positions, {7})
        self.assertEqual({display_width(line) for line in lines}, {15})


if __name__ == "__main__":
    unittest.main()
