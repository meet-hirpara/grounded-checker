# Grounded or not

Run tests: `python -m unittest`.
Run the CLI: `python checker.py data/policy.txt "Your answer here"`.
The checker splits an answer into sentence claims and compares each with numbered policy lines.
It normalizes a small, readable set of synonyms and compares numeric values without regard to order.
It checks negation and rejects extra claim terms or omitted salient terms from an initial `If` condition.
Each result prints `SUPPORTED` or `NOT_SUPPORTED`, the matched line (or `none`), and a short reason.

## Known limitations

- Word order is not modeled: `Every 15 minutes an order is delivered.` is wrongly `SUPPORTED` (line 1).
- Number words are not parsed: `Every order is delivered within fifteen minutes.` is wrongly `NOT_SUPPORTED` (line 1; says no number, policy says 15).
- Subject/pronoun variations are not normalized: `We deliver every order within 15 minutes.` is wrongly `NOT_SUPPORTED` (line 1; adds unsupported detail: we).
- Qualifiers can be dropped. `Orders of Rs 500 get a discount coupon.` outputs `SUPPORTED | policy: line 2 | claim matches policy line 2 | Orders of Rs 500 get a discount coupon.` The working-day qualifier is also missed: `If the food arrives spoiled, the refund is given within 5 days.` outputs `SUPPORTED | policy: line 5 | claim matches policy line 5 | If the food arrives spoiled, the refund is given within 5 days.`
- Claims are split only at sentence ends: `Every order is delivered within 15 minutes and orders above Rs 500 get a discount coupon.` outputs `NOT_SUPPORTED | policy: line 1 | answer says 15, 500, policy says 15 | Every order is delivered within 15 minutes and orders above Rs 500 get a discount coupon.`
- The generic word list in `_missing_condition_terms` (including `order`, `placing`, and `working`) is tuned to this policy; it can overlook meaningful condition qualifiers in other policies.

## Example cases

- `data/policy.txt`: the food delivery policy used as the reference text
- `data/cases.json`: my three cases (supported, not supported, partly supported), with the expected verdict for every claim
