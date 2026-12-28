import pytest

from app.modules.analyses.defects import DefectType
from app.modules.inspections.service import derive_was_overridden


@pytest.mark.parametrize("defect_type", DefectType)
def test_accepting_the_prediction_is_not_an_override(defect_type: DefectType) -> None:
    assert derive_was_overridden(defect_type, defect_type) is False


@pytest.mark.parametrize(
    ("predicted", "final"),
    [
        (DefectType.DENT, DefectType.PAINT_ISSUE),
        (DefectType.DENT, DefectType.NO_DEFECT),
        (DefectType.NO_DEFECT, DefectType.SCRATCH),
    ],
)
def test_a_different_decision_is_an_override(predicted: DefectType, final: DefectType) -> None:
    assert derive_was_overridden(predicted, final) is True


@pytest.mark.parametrize("final", DefectType)
def test_without_a_prediction_there_is_no_override_status(final: DefectType) -> None:
    assert derive_was_overridden(None, final) is None
