"""Small, deterministic policy claim checker (standard library only)."""

import re
import sys
from dataclasses import dataclass
from pathlib import Path


# Readable normalization map: terms in each group are treated as equivalent.
SYNONYMS = {
    "delivery": {"delivered", "deliver", "arrive", "arrives", "arrival"},
    "order": {"orders", "order", "food"},
    "cancel": {"cancel", "cancels", "cancellation", "cancelled", "canceled"},
    "refund": {"refund", "refunded", "refunds"},
    "coupon": {"coupon", "coupons"},
}

STOP_WORDS = {
    "a", "an", "and", "are", "as", "also", "be", "been", "being", "by",
    "do", "does", "for", "from", "get", "give", "given", "has", "have",
    "if", "in", "is", "it", "my", "of", "on", "or", "our", "the", "their",
    "then", "this", "to", "upon", "will", "with", "you", "your",
}
NEGATIONS = {"no", "not", "never", "without", "cannot", "can't", "won't"}


def _canonicalize(word):
    word = word.lower()
    for canonical, variants in SYNONYMS.items():
        if word in variants:
            return canonical
    return word


def _features(text):
    words = re.findall(r"\b[\w%]+\b", text.lower())
    numbers = re.findall(r"\d+(?:\.\d+)?%?", text)
    concepts = {_canonicalize(w) for w in words if w not in STOP_WORDS and not w.isdigit()}
    negated = bool(set(words) & NEGATIONS)
    return concepts, sorted(numbers), negated


def _missing_condition_terms(policy_text, claim_terms):
    """Return missing terms unless any OR branch of an initial If is covered."""
    match = re.match(r"\s*if\s+(.+?)(?:,|\bthen\b)", policy_text, re.IGNORECASE)
    if not match:
        return set()
    generic = {"order", "food", "minute", "minutes", "hour", "hours", "day", "days", "working", "placing"}
    # Split explicit alternatives. Each branch is a sufficient condition;
    # conjunctions within a branch still require all of that branch's terms.
    branches = re.split(r"\bor\b", match.group(1), flags=re.IGNORECASE)
    required_groups = []
    for branch in branches:
        terms, _, _ = _features(branch)
        required = terms - generic
        if required:
            required_groups.append(required)
    if not required_groups or any(group <= claim_terms for group in required_groups):
        return set()
    return min(required_groups, key=lambda group: len(group - claim_terms)) - claim_terms


@dataclass
class PolicyLine:
    number: int
    text: str


def parse_policy(text):
    """Parse numbered policy entries, falling back to non-empty text lines."""
    lines = []
    for raw in text.splitlines():
        match = re.match(r"\s*(\d+)\.\s*(.+)", raw)
        if match:
            lines.append(PolicyLine(int(match.group(1)), match.group(2).strip()))
    if not lines:
        lines = [PolicyLine(i, raw.strip()) for i, raw in enumerate(
            (line for line in text.splitlines() if line.strip()), 1
        )]
    return lines


def read_policy(path):
    return parse_policy(Path(path).read_text(encoding="utf-8"))


def split_claims(answer):
    return [part.strip() for part in re.split(r"(?<=[.!?])\s+", answer.strip()) if part.strip()]


def check_claim(claim, policy_lines):
    claim_terms, claim_numbers, claim_negated = _features(claim)
    scored = []
    for line in policy_lines:
        terms, numbers, negated = _features(line.text)
        overlap = len(claim_terms & terms)
        if overlap:
            scored.append((overlap, line, terms, numbers, negated))
    if not scored:
        return {"claim": claim, "verdict": "NOT_SUPPORTED", "policy_line": "none",
                "reason": "no matching policy terms"}

    _, line, terms, numbers, negated = max(scored, key=lambda item: (item[0], -item[1].number))
    reference = f"line {line.number}"
    if claim_numbers != numbers and (claim_numbers or numbers):
        return {"claim": claim, "verdict": "NOT_SUPPORTED", "policy_line": reference,
                "reason": f"answer says {', '.join(claim_numbers) or 'no number'}, policy says {', '.join(numbers) or 'no number'}"}
    if claim_negated != negated:
        return {"claim": claim, "verdict": "NOT_SUPPORTED", "policy_line": reference,
                "reason": "answer and policy differ on negation"}
    missing_condition = _missing_condition_terms(line.text, claim_terms)
    if missing_condition:
        return {"claim": claim, "verdict": "NOT_SUPPORTED", "policy_line": reference,
                "reason": "drops the condition: " + ", ".join(sorted(missing_condition))}
    extra = claim_terms - terms
    if extra:
        return {"claim": claim, "verdict": "NOT_SUPPORTED", "policy_line": reference,
                "reason": "claim adds unsupported detail: " + ", ".join(sorted(extra))}
    return {"claim": claim, "verdict": "SUPPORTED", "policy_line": reference,
            "reason": f"claim matches policy {reference}"}


def check_answer(reference_text, answer):
    """Return one verdict record per sentence claim in answer."""
    if isinstance(reference_text, Path):
        policy_lines = read_policy(reference_text)
    elif isinstance(reference_text, str):
        try:
            is_file = Path(reference_text).exists()
        except OSError:
            is_file = False
        policy_lines = read_policy(reference_text) if is_file else parse_policy(reference_text)
    else:
        policy_lines = parse_policy(str(reference_text))
    return [check_claim(claim, policy_lines) for claim in split_claims(answer)]


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 2:
        print('Usage: python checker.py POLICY_FILE "answer text"', file=sys.stderr)
        return 2
    for result in check_answer(argv[0], argv[1]):
        print(f"{result['verdict']} | policy: {result['policy_line']} | {result['reason']} | {result['claim']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
