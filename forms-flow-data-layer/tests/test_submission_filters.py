"""Tests for submission query input validation (NoSQL operator injection)."""

import pytest

from src.graphql.service.submission_service import validate_submission_query
from src.models.formio.submission import SubmissionsModel


@pytest.mark.parametrize(
    "filters",
    [
        {"name": "John", "age": 30, "active": True, "note": None},
        {"applicant.address.city": "Victoria"},
        {"date-field_1": "01-02-2026"},
        None,
        {},
    ],
)
def test_valid_filters(filters):
    """Plain field names with scalar values are accepted."""
    validate_submission_query(filters, ["name", "applicant.address"], "created", "desc")


@pytest.mark.parametrize(
    "filters",
    [
        {"name": {"$ne": None}},
        {"name": {"$regex": ".*"}},
        {"name": ["a", "b"]},
        {"$where": "sleep(1000)"},
        {"name.$ne": "x"},
        {"data..name": "x"},
        {"name": "x" * 201},
        "not-an-object",
    ],
)
def test_invalid_filters_rejected(filters):
    """Operators, arrays, objects and odd field paths are rejected."""
    with pytest.raises(ValueError):
        validate_submission_query(filters, None, "created", "desc")


@pytest.mark.parametrize(
    "selected, sort_by, sort_order",
    [
        (["$where"], "created", "desc"),
        (["name"], "$natural", "desc"),
        (["name"], "created", "sideways"),
    ],
)
def test_invalid_fields_and_sort_rejected(selected, sort_by, sort_order):
    """Selected fields and sort options are validated too."""
    with pytest.raises(ValueError):
        validate_submission_query(None, selected, sort_by, sort_order)


def test_match_stage_escapes_regex():
    """String filters match literally (no regex injection or ReDoS)."""
    stage = SubmissionsModel._build_match_stage([], {"name": "(a+)+$"})
    assert stage["data.name"] == {"$regex": r"\(a\+\)\+\$", "$options": "i"}


def test_match_stage_scalars_and_dates():
    """Numbers/booleans match exactly; DD-MM-YYYY strings become a day range."""
    stage = SubmissionsModel._build_match_stage(
        [], {"age": 30, "ok": False, "dob": "01-02-2026"}
    )
    assert stage["data.age"] == 30
    assert stage["data.ok"] is False
    assert set(stage["data.dob"]) == {"$gte", "$lt"}


def test_match_stage_rejects_operator_objects():
    """Operator objects never reach the MongoDB query."""
    with pytest.raises(ValueError):
        SubmissionsModel._build_match_stage([], {"name": {"$ne": None}})
