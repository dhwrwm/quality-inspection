import json

import pytest

from app.modules.analyses.defects import DefectType
from app.modules.analyses.vision import ANSWER_SCHEMA, VisionError, VisionErrorCode, parse_answer


@pytest.mark.parametrize("defect_type", DefectType)
def test_every_defect_type_is_accepted(defect_type: DefectType) -> None:
    text = json.dumps({"predicted_defect_type": defect_type.value, "confidence": 0.83})

    prediction = parse_answer(text)

    assert prediction.defect_type == defect_type
    assert prediction.confidence == 0.83
    assert prediction.raw_response == {"text": text}


def test_confidence_is_optional() -> None:
    assert parse_answer('{"predicted_defect_type": "Dent"}').confidence is None


@pytest.mark.parametrize(
    "text",
    [
        "",
        "It looks like a dent.",
        '```json\n{"predicted_defect_type": "Dent"}\n```',
        '{"predicted_defect_type": "Dent"',
        "{}",
        "[]",
        '{"predicted_defect_type": "Rust", "confidence": 0.9}',
        '{"predicted_defect_type": "dent", "confidence": 0.9}',
        '{"predicted_defect_type": null}',
        '{"predicted_defect_type": "Dent", "confidence": 1.5}',
        '{"predicted_defect_type": "Dent", "confidence": -0.1}',
        '{"predicted_defect_type": "Dent", "confidence": NaN}',
    ],
)
def test_unusable_answers_are_rejected_and_kept_for_debugging(text: str) -> None:
    with pytest.raises(VisionError) as error:
        parse_answer(text)

    assert error.value.code == VisionErrorCode.INVALID_RESPONSE
    assert error.value.raw_response == {"text": text}


def test_raw_answer_can_be_stored_by_postgresql() -> None:
    with pytest.raises(VisionError) as error:
        parse_answer("a\x00b\ud800" + "x" * 20_000)

    assert error.value.raw_response["text"].startswith("ab?x")
    assert len(error.value.raw_response["text"]) == 10_000


def test_schema_offers_exactly_the_taxonomy() -> None:
    assert ANSWER_SCHEMA["properties"]["predicted_defect_type"]["enum"] == [
        "Scratch",
        "Dent",
        "Paint Issue",
        "Missing Component",
        "No Defect",
    ]
