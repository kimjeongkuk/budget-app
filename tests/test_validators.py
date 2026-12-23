"""입력 검증 시험: 올바른 값은 통과하고 잘못된 값은 막히는지 확인한다."""

import unittest

from budget_app.validators import (
    InputError,
    parse_amount,
    parse_category,
    parse_date,
    parse_type,
)


class ValidatorTest(unittest.TestCase):
    def test_올바른_입력은_통과(self) -> None:
        self.assertEqual(parse_date(" 2024-01-15 "), "2024-01-15")
        self.assertEqual(parse_type("Income"), "income")
        self.assertEqual(parse_amount("15,000"), 15000)
        self.assertEqual(parse_category("food", ["food", "rent"]), "food")

    def test_잘못된_날짜는_오류(self) -> None:
        for text in ("2024-13-40", "2024-02-30", "2024-1-5", "어제", ""):
            with self.assertRaises(InputError):
                parse_date(text)

    def test_잘못된_금액은_오류(self) -> None:
        for text in ("0", "-500", "3.5", "abc", ""):
            with self.assertRaises(InputError):
                parse_amount(text)

    def test_허용되지_않은_타입은_오류(self) -> None:
        with self.assertRaises(InputError):
            parse_type("loan")

    def test_없는_카테고리는_오류(self) -> None:
        with self.assertRaises(InputError):
            parse_category("game", ["food", "rent"])


if __name__ == "__main__":
    unittest.main()