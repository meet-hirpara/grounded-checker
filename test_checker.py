import json
import unittest
from pathlib import Path

from checker import check_answer


ROOT = Path(__file__).parent


class CheckerCasesTest(unittest.TestCase):
    def test_examples_from_cases_json(self):
        cases = json.loads((ROOT / "data" / "cases.json").read_text(encoding="utf-8"))
        policy = ROOT / "data" / cases["policy_file"]
        for case in cases["cases"]:
            with self.subTest(case=case["id"]):
                actual = check_answer(policy, case["answer"])
                expected = [item["verdict"] for item in case["expected"]]
                self.assertEqual(expected, [item["verdict"] for item in actual])


class CheckerRegressionTest(unittest.TestCase):
    POLICY = ROOT / "data" / "policy.txt"

    def test_reordered_numbers_match(self):
        result = check_answer(self.POLICY, "You get a 25% refund if you cancel after 5 minutes.")[0]
        self.assertEqual("SUPPORTED", result["verdict"])
        self.assertEqual("line 4", result["policy_line"])

    def test_missing_if_condition_is_not_supported(self):
        result = check_answer(self.POLICY, "You get a full refund within 5 minutes of placing the order.")[0]
        self.assertEqual("NOT_SUPPORTED", result["verdict"])
        self.assertEqual("line 3", result["policy_line"])
        self.assertIn("drops the condition: cancel", result["reason"])

    def test_one_or_condition_branch_is_sufficient(self):
        result = check_answer(
            self.POLICY,
            "If the order is wrong, the refund is given within 5 working days.",
        )[0]
        self.assertEqual("SUPPORTED", result["verdict"])
        self.assertEqual("line 5", result["policy_line"])

    def test_policy_text_matches_file_parsing(self):
        policy_text = self.POLICY.read_text(encoding="utf-8")
        answer = (
            "Every order is delivered within 15 minutes. "
            "Orders above Rs 500 get a discount coupon. "
            "If you cancel within 5 minutes of placing the order, you get a full refund. "
            "If you cancel after 5 minutes of placing the order, you get a 25% refund. "
            "If the food arrives spoiled or the order is wrong, the refund is given within 5 working days."
        )

        self.assertEqual(
            check_answer(self.POLICY, answer),
            check_answer(policy_text, answer),
        )

    def test_numbered_policy_text_ignores_title_and_numbers(self):
        result = check_answer(
            "Food Policy\n1. Every order is delivered within 15 minutes.",
            "Every order is delivered within 15 minutes.",
        )[0]
        self.assertEqual("SUPPORTED", result["verdict"])
        self.assertEqual("line 1", result["policy_line"])


if __name__ == "__main__":
    unittest.main()
