from decimal import Decimal, ROUND_HALF_UP

GRADING_SCALE: list[tuple[Decimal, str, Decimal]] = [
    (Decimal("85"), "A", Decimal("4.00")),
    (Decimal("80"), "A-", Decimal("3.70")),
    (Decimal("75"), "B+", Decimal("3.30")),
    (Decimal("70"), "B", Decimal("3.00")),
    (Decimal("65"), "B-", Decimal("2.70")),
    (Decimal("61"), "C+", Decimal("2.30")),
    (Decimal("58"), "C", Decimal("2.00")),
    (Decimal("55"), "C-", Decimal("1.70")),
    (Decimal("50"), "D", Decimal("1.00")),
    (Decimal("0"), "F", Decimal("0.00")),
]


def compute_grade(total_marks: Decimal | float | int) -> tuple[str, Decimal]:
    """Map total marks (0..100) to (grade_letter, grade_points) on a 4.00 scale."""
    score = Decimal(str(total_marks)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if score < Decimal("0") or score > Decimal("100"):
        raise ValueError("Total marks must be between 0 and 100.")
    for threshold, letter, points in GRADING_SCALE:
        if score >= threshold:
            return letter, points
    return "F", Decimal("0.00")


def compute_weighted_gpa(items: list[tuple[Decimal, int]]) -> Decimal:
    """Compute credit-hour weighted GPA from a list of (grade_points, credit_hours)."""
    total_credits = sum(credits for _, credits in items if credits > 0)
    if total_credits == 0:
        return Decimal("0.00")
    weighted_sum = sum(points * Decimal(credits) for points, credits in items if credits > 0)
    return (weighted_sum / Decimal(total_credits)).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
