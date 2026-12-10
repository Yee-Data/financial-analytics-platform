
from pathlib import Path
from datetime import date
from bs4 import BeautifulSoup


# 1. Load and parse the filing
def load_filing(filing_path: Path):
    if not filing_path.is_file():
        raise FileNotFoundError(filing_path)

    return BeautifulSoup(
        filing_path.read_bytes(),
        "xml",
    )


# 2. Discover numeric XBRL facts
def get_numeric_facts(soup):
    return soup.find_all("ix:nonFraction")


# 3. Extract document metadata
def get_metadata(soup, tag_name):
    matches = soup.find_all(
        "ix:nonNumeric",
        attrs={"name": tag_name},
    )

    values = {
        " ".join(fact.get_text().split())
        for fact in matches
    }

    if not values:
        return None

    if len(values) > 1:
        raise ValueError(
            f"Conflicting metadata: {tag_name}"
        )

    return next(iter(values))


# 4. Build reporting context dictionary
def build_context_lookup(soup):
    lookup = {}

    for context in soup.find_all("context"):

        start = context.find("startDate")
        end = context.find("endDate")
        instant = context.find("instant")
        entity = context.find("identifier")

        members = (
            context.find_all("explicitMember")
            + context.find_all("typedMember")
        )

        lookup[context["id"]] = {
            "start_date": (
                start.get_text(strip=True)
                if start else None
            ),
            "end_date": (
                end.get_text(strip=True)
                if end else None
            ),
            "instant": (
                instant.get_text(strip=True)
                if instant else None
            ),
            "entity": (
                entity.get_text(strip=True)
                if entity else None
            ),
            "dimensions": [
                member.get_text(strip=True)
                for member in members
            ],
        }

    return lookup


# 5. Identify the annual reporting period
def resolve_annual_period(
    context_lookup,
    report_date,
    cik,
):
    candidates = set()

    for context in context_lookup.values():

        start = context["start_date"]
        end = context["end_date"]

        if not start or not end:
            continue

        if end != report_date:
            continue

        if context["dimensions"]:
            continue

        if context["entity"] != cik:
            continue

        duration = (
            date.fromisoformat(end)
            - date.fromisoformat(start)
        ).days + 1

        if 350 <= duration <= 380:
            candidates.add((start, end))

    if len(candidates) != 1:
        raise ValueError(
            f"Ambiguous or missing annual period: "
            f"{candidates}"
        )

    return next(iter(candidates))


# 6. Identify USD monetary units
def get_usd_unit_ids(soup):

    usd_units = set()

    for unit in soup.find_all("unit"):

        if unit.find("divide"):
            continue

        measures = unit.find_all("measure")

        if len(measures) != 1:
            continue

        measure = measures[0].get_text(strip=True)

        if measure == "iso4217:USD":
            usd_units.add(unit["id"])

    return usd_units
