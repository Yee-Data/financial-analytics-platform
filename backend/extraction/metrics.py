
from decimal import Decimal



METRIC_TAGS = {
    "revenue": [
        "us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax",
        "us-gaap:Revenues",
        "us-gaap:SalesRevenueNet",
    ],

    "operating_income": [
        "us-gaap:OperatingIncomeLoss",
    ],

    "net_income": [
        "us-gaap:NetIncomeLoss",
    ],

    "operating_cash_flow": [
        "us-gaap:NetCashProvidedByUsedInOperatingActivities",
    ],

    "capital_expenditure": [
        "us-gaap:PaymentsToAcquirePropertyPlantAndEquipment",
        "us-gaap:PaymentsToAcquireProductiveAssets",
        "nvda:PurchasesOfPropertyAndEquipmentAndIntangibleAssets",
    ],
}


def normalize_value(fact):

    raw_value = fact.get_text(strip=True)

    clean_value = raw_value.replace(",", "")

    value = Decimal(clean_value)

    scale = int(fact.get("scale", "0"))

    value = value * (Decimal(10) ** scale)

    if fact.get("sign") == "-":
        value = -value

    return value

def extract_metric(
    tag_names,
    facts,
    context_lookup,
    start_date,
    end_date,
    cik,
    usd_units,
):

    for tag_name in tag_names:

        matches = []

        for fact in facts:

            if fact.get("name") != tag_name:
                continue

            context_id = fact.get("contextRef")

            context = context_lookup.get(context_id)

            if context is None:
                continue

            if context["entity"] != cik:
                continue

            if context["start_date"] != start_date:
                continue

            if context["end_date"] != end_date:
                continue

            if context["dimensions"]:
                continue

            if fact.get("unitRef") not in usd_units:
                continue

            if fact.get("xsi:nil") in ("true", "1"):
                continue

            value = normalize_value(fact)

            matches.append({
                "value": value,
                "tag": tag_name,
                "context_id": context_id,
                "unit_ref": fact.get("unitRef"),
                "raw_value": fact.get_text(strip=True),
                "scale": fact.get("scale", "0"),
                "sign": fact.get("sign"),
                "fact_id": fact.get("id"),
            })

        if not matches:
            continue

        unique_values = {
            match["value"]
            for match in matches
        }

        if len(unique_values) > 1:
            raise ValueError(
                f"Conflicting values for {tag_name}: "
                f"{unique_values}"
            )

        return matches[0]

    return None

def extract_financial_record(
    facts,
    context_lookup,
    start_date,
    end_date,
    cik,
    usd_units,
):

    record = {}
    evidence = {}

    for metric_name, tag_names in METRIC_TAGS.items():

        result = extract_metric(
            tag_names,
            facts,
            context_lookup,
            start_date,
            end_date,
            cik,
            usd_units,
        )

        if result is None:

            record[metric_name] = None
            evidence[metric_name] = None

        else:

            value = result["value"]

            if metric_name == "capital_expenditure":
                value = abs(value)

            record[metric_name] = value
            evidence[metric_name] = result

    return record, evidence
