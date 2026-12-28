import pytest

from app.modules.analyses.defects import DefectType
from app.modules.dashboard.schemas import Dashboard
from app.modules.dashboard.service import DecisionCount, calculate_dashboard

NO_DEFECT, SCRATCH, DENT = DefectType.NO_DEFECT, DefectType.SCRATCH, DefectType.DENT


def test_worked_example_from_the_assignment() -> None:
    dashboard = calculate_dashboard(
        [
            DecisionCount(NO_DEFECT, False, 5),
            DecisionCount(NO_DEFECT, True, 1),
            DecisionCount(SCRATCH, False, 1),
            DecisionCount(DENT, False, 2),
            DecisionCount(DefectType.PAINT_ISSUE, True, 1),
        ]
    )

    assert dashboard == Dashboard(
        total_inspected=10,
        passed=6,
        rejected=4,
        defect_rate=40.0,
        ai_accepted=8,
        ai_predictions=10,
        ai_acceptance_rate=80.0,
        defect_breakdown={
            DefectType.SCRATCH: 1,
            DefectType.DENT: 2,
            DefectType.PAINT_ISSUE: 1,
            DefectType.MISSING_COMPONENT: 0,
        },
    )


def test_failed_ai_calls_count_as_inspected_but_not_for_acceptance() -> None:
    dashboard = calculate_dashboard(
        [
            DecisionCount(DENT, False, 1),
            DecisionCount(DENT, True, 1),
            DecisionCount(DENT, None, 2),
            DecisionCount(NO_DEFECT, None, 1),
        ]
    )

    assert (dashboard.total_inspected, dashboard.passed, dashboard.rejected) == (5, 1, 4)
    assert dashboard.defect_rate == 80.0
    assert (dashboard.ai_accepted, dashboard.ai_predictions) == (1, 2)
    assert dashboard.ai_acceptance_rate == 50.0


def test_rates_are_none_without_inspections() -> None:
    dashboard = calculate_dashboard([])

    assert dashboard.total_inspected == 0
    assert dashboard.defect_rate is None
    assert dashboard.ai_acceptance_rate is None
    assert set(dashboard.defect_breakdown.values()) == {0}


def test_acceptance_rate_is_none_when_every_ai_call_failed() -> None:
    dashboard = calculate_dashboard([DecisionCount(NO_DEFECT, None, 2)])

    assert dashboard.defect_rate == 0.0
    assert dashboard.ai_acceptance_rate is None


@pytest.mark.parametrize(("rejected", "expected"), [(1, 33.3), (2, 66.7)])
def test_rates_have_one_decimal(rejected: int, expected: float) -> None:
    dashboard = calculate_dashboard(
        [DecisionCount(DENT, False, rejected), DecisionCount(NO_DEFECT, False, 3 - rejected)]
    )

    assert dashboard.defect_rate == expected
