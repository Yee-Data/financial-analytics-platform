
import pytest
from bs4 import BeautifulSoup

from extraction.parser import (
    resolve_annual_period,
    get_metadata,
    get_usd_unit_ids,
    build_context_lookup,
)


CIK = "0000320193"
REPORT_DATE = "2025-09-27"


# Reusable context generator

def make_context(
    start="2024-09-29",
    end=REPORT_DATE,
    entity=CIK,
    dimensions=None,
):
    return {
        "start_date": start,
        "end_date": end,
        "instant": None,
        "entity": entity,
        "dimensions": dimensions or [],
    }


# T18: Standard 52-week fiscal period

def test_valid_52_week_period():

    contexts = {"c-1": make_context()}

    result = resolve_annual_period(
        contexts, REPORT_DATE, CIK
    )

    assert result == ("2024-09-29", REPORT_DATE)


# T19: Valid 53-week fiscal period

def test_valid_53_week_period():

    contexts = {
        "c-1": make_context(
            start="2022-09-25",
            end="2023-09-30",
        )
    }

    result = resolve_annual_period(
        contexts, "2023-09-30", CIK
    )

    assert result == ("2022-09-25", "2023-09-30")


# T20: Reject quarterly periods

def test_reject_quarterly_period():

    contexts = {
        "c-1": make_context(start="2025-06-29")
    }

    with pytest.raises(ValueError):
        resolve_annual_period(
            contexts, REPORT_DATE, CIK
        )


# T21: Reject segment-level contexts

def test_reject_segment_context():

    contexts = {
        "c-1": make_context(
            dimensions=["AmericasSegment"]
        )
    }

    with pytest.raises(ValueError):
        resolve_annual_period(
            contexts, REPORT_DATE, CIK
        )


# T22: Reject incorrect company

def test_reject_wrong_company():

    contexts = {
        "c-1": make_context(entity="0000000001")
    }

    with pytest.raises(ValueError):
        resolve_annual_period(
            contexts, REPORT_DATE, CIK
        )


# T23: Reject ambiguous annual periods

def test_ambiguous_annual_period():

    contexts = {
        "c-1": make_context(),
        "c-2": make_context(start="2024-09-28"),
    }

    with pytest.raises(ValueError):
        resolve_annual_period(
            contexts, REPORT_DATE, CIK
        )


# T24: Accept identical annual periods

def test_duplicate_annual_period():

    contexts = {
        "c-1": make_context(),
        "c-2": make_context(),
    }

    result = resolve_annual_period(
        contexts, REPORT_DATE, CIK
    )

    assert result == ("2024-09-29", REPORT_DATE)


# T25: Missing fiscal metadata

def test_missing_metadata():

    soup = BeautifulSoup(
        "<root></root>", "xml"
    )

    result = get_metadata(
        soup, "dei:DocumentFiscalYearFocus"
    )

    assert result is None


# T26: Conflicting fiscal metadata

def test_conflicting_metadata():

    xml = """
    <root xmlns:ix="http://www.xbrl.org/2013/inlineXBRL">
        <ix:nonNumeric name="dei:DocumentFiscalYearFocus">
            2025
        </ix:nonNumeric>
        <ix:nonNumeric name="dei:DocumentFiscalYearFocus">
            2024
        </ix:nonNumeric>
    </root>
    """

    soup = BeautifulSoup(xml, "xml")

    with pytest.raises(ValueError, match="Conflicting"):
        get_metadata(
            soup, "dei:DocumentFiscalYearFocus"
        )


# T27: Identify valid USD currency units

def test_usd_unit_detection():

    xml = """
    <root>
        <unit id="usd">
            <measure>iso4217:USD</measure>
        </unit>
        <unit id="U_USD">
            <measure>iso4217:USD</measure>
        </unit>
        <unit id="eur">
            <measure>iso4217:EUR</measure>
        </unit>
        <unit id="shares">
            <measure>xbrli:shares</measure>
        </unit>
    </root>
    """

    soup = BeautifulSoup(xml, "xml")

    assert get_usd_unit_ids(soup) == {
        "usd", "U_USD"
    }


# T28: Exclude compound units

def test_exclude_compound_units():

    xml = """
    <root>
        <unit id="usd">
            <measure>iso4217:USD</measure>
        </unit>
        <unit id="usd_per_share">
            <divide>
                <unitNumerator>
                    <measure>iso4217:USD</measure>
                </unitNumerator>
                <unitDenominator>
                    <measure>xbrli:shares</measure>
                </unitDenominator>
            </divide>
        </unit>
    </root>
    """

    soup = BeautifulSoup(xml, "xml")

    assert get_usd_unit_ids(soup) == {"usd"}


# T29: Parse XBRL context correctly

def test_build_context_lookup():

    xml = """
    <root>
        <context id="c-1">
            <entity>
                <identifier>0000320193</identifier>
            </entity>
            <period>
                <startDate>2024-09-29</startDate>
                <endDate>2025-09-27</endDate>
            </period>
        </context>
    </root>
    """

    soup = BeautifulSoup(xml, "xml")

    contexts = build_context_lookup(soup)

    assert contexts["c-1"]["entity"] == CIK
    assert contexts["c-1"]["start_date"] == "2024-09-29"
    assert contexts["c-1"]["end_date"] == REPORT_DATE
    assert contexts["c-1"]["dimensions"] == []
    assert contexts["c-1"]["instant"] is None
