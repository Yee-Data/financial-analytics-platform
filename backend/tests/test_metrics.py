
from decimal import Decimal

import pytest
from bs4 import BeautifulSoup

from extraction.metrics import normalize_value


@pytest.mark.parametrize(
    "raw_value, scale, sign, expected",
    [
        ("133,050", "6", None, "133050000000"),
        ("3,236", "6", None, "3236000000"),
        ("12,715", "6", "-", "-12715000000"),
        ("3.4", "9", None, "3400000000"),
        ("500", "0", None, "500"),
        ("0", "6", None, "0"),
        ("125", "-2", None, "1.25"),
    ],
)
def test_normalize_value(raw_value, scale, sign, expected):

    soup = BeautifulSoup(
        f'<fact scale="{scale}">{raw_value}</fact>',
        "xml",
    )

    fact = soup.find("fact")

    if sign is not None:
        fact["sign"] = sign

    actual = normalize_value(fact)

    assert actual == Decimal(expected)

from extraction.metrics import (
    extract_metric,
    extract_financial_record,
)


# Shared test configuration

TAG = "us-gaap:OperatingIncomeLoss"

START_DATE = "2024-09-29"
END_DATE = "2025-09-27"
CIK = "0000320193"
USD_UNITS = {"usd"}


# Reusable synthetic XBRL fact generator

def make_fact(
    value="133,050",
    tag=TAG,
    context_id="c-1",
    unit="usd",
    scale="6",
    sign=None,
):

    soup = BeautifulSoup(
        f'<fact name="{tag}" '
        f'contextRef="{context_id}" '
        f'unitRef="{unit}" '
        f'scale="{scale}">'
        f'{value}</fact>',
        "xml",
    )

    fact = soup.find("fact")

    if sign is not None:
        fact["sign"] = sign

    return fact


# Reusable context fixture

@pytest.fixture
def contexts():

    return {
        "c-1": {
            "start_date": START_DATE,
            "end_date": END_DATE,
            "entity": CIK,
            "dimensions": [],
        },

        "c-2": {
            "start_date": "2023-10-01",
            "end_date": "2024-09-28",
            "entity": CIK,
            "dimensions": [],
        },

        "c-3": {
            "start_date": START_DATE,
            "end_date": END_DATE,
            "entity": CIK,
            "dimensions": ["AmericasSegment"],
        },

        "c-4": {
            "start_date": START_DATE,
            "end_date": END_DATE,
            "entity": "0000000001",
            "dimensions": [],
        },
    }


# Reusable extraction helper

def run_extraction(facts, contexts, tags=None):

    return extract_metric(
        tags if tags is not None else [TAG],
        facts,
        contexts,
        START_DATE,
        END_DATE,
        CIK,
        USD_UNITS,
    )


# T08: Correct financial fact

def test_extract_correct_fact(contexts):

    result = run_extraction(
        [make_fact()],
        contexts,
    )

    assert result["value"] == Decimal("133050000000")


# T09: Incorrect fiscal period

def test_ignore_previous_year(contexts):

    facts = [
        make_fact("123,216", context_id="c-2"),
        make_fact("133,050"),
    ]

    result = run_extraction(facts, contexts)

    assert result["value"] == Decimal("133050000000")


# T10: Segment-level fact

def test_ignore_segment_fact(contexts):

    facts = [
        make_fact("72,480", context_id="c-3"),
        make_fact("133,050"),
    ]

    result = run_extraction(facts, contexts)

    assert result["value"] == Decimal("133050000000")


# T11: Incorrect currency

def test_ignore_incorrect_currency(contexts):

    result = run_extraction(
        [make_fact(unit="eur")],
        contexts,
    )

    assert result is None


# T12: Missing metric

def test_missing_metric(contexts):

    result = run_extraction([], contexts)

    assert result is None


# T13: Identical duplicate facts

def test_identical_duplicate_facts(contexts):

    facts = [
        make_fact("133,050"),
        make_fact("133,050"),
    ]

    result = run_extraction(facts, contexts)

    assert result["value"] == Decimal("133050000000")


# T14: Conflicting duplicate facts

def test_conflicting_duplicate_facts(contexts):

    facts = [
        make_fact("133,050"),
        make_fact("140,000"),
    ]

    with pytest.raises(ValueError, match="Conflicting"):

        run_extraction(facts, contexts)


# T15: Fallback XBRL tag

def test_fallback_tag(contexts):

    fallback = "us-gaap:PaymentsToAcquireProductiveAssets"

    facts = [
        make_fact("3,236", tag=fallback),
    ]

    result = run_extraction(
        facts,
        contexts,
        tags=[
            "us-gaap:PaymentsToAcquirePropertyPlantAndEquipment",
            fallback,
        ],
    )

    assert result["value"] == Decimal("3236000000")
    assert result["tag"] == fallback


# T16: Incorrect company identifier

def test_ignore_incorrect_company(contexts):

    result = run_extraction(
        [make_fact(context_id="c-4")],
        contexts,
    )

    assert result is None


# T17: CapEx sign standardization

def test_capex_positive_expenditure(contexts):

    facts = [
        make_fact(
            "12,715",
            tag="us-gaap:PaymentsToAcquirePropertyPlantAndEquipment",
            sign="-",
        )
    ]

    record, evidence = extract_financial_record(
        facts,
        contexts,
        START_DATE,
        END_DATE,
        CIK,
        USD_UNITS,
    )

    assert record["capital_expenditure"] == Decimal(
        "12715000000"
    )

    assert evidence["capital_expenditure"]["value"] == Decimal(
        "-12715000000"
    )
