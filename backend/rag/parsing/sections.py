
import re
import unicodedata


TARGET_SECTIONS = {
    "1": "Business",
    "1A": "Risk Factors",
    "7": "Management Discussion and Analysis",
    "7A": "Market Risk",
}


SECTION_PATTERNS = {
    "1": r"business",
    "1A": r"risk\s+factors",
    "1B": r"unresolved\s+staff\s+comments",
    "1C": r"cybersecurity",
    "2": r"properties",
    "3": r"legal\s+proceedings",
    "4": r"mine\s+safety",
    "5": r"market\s+for",
    "6": r"(reserved|selected\s+financial)",
    "7": r"management\S*\s+discussion",
    "7A": r"quantitative\s+and\s+qualitative",
    "8": r"financial\s+statements",
}


BLOCK_TAGS = [
    "div",
    "p",
    "span",
    "h1",
    "h2",
    "h3",
    "h4",
]


def normalize_text(text):

    text = unicodedata.normalize("NFKC", text)

    return " ".join(text.split())


def identify_section(text):

    text = normalize_text(text)

    if not text or len(text) > 250:
        return None

    for section, title_pattern in SECTION_PATTERNS.items():

        pattern = (
            rf"^item\s*{section}\s*[.:\-]?\s+"
            rf"{title_pattern}"
        )

        if re.match(pattern, text, re.IGNORECASE):
            return section

    return None


def identify_section_from_id(block):

    element_id = block.get("id", "")

    match = re.match(
        r"^item[_-](\d+[a-z]?)(?:[_-]|$)",
        element_id,
        re.IGNORECASE,
    )

    if not match:
        return None

    section = match.group(1).upper()

    if section not in SECTION_PATTERNS:
        return None

    text = normalize_text(
        block.get_text("", strip=False)
    )

    if not text or len(text) > 250:
        return None

    # Confirm that the visible text starts
    # with the same section number.
    if not re.match(
        rf"^item\s*{section}(?![a-z0-9])",
        text,
        re.IGNORECASE,
    ):
        return None

    return section


def detect_section_headings(soup):

    blocks = soup.find_all(BLOCK_TAGS)

    headings = []

    for index, block in enumerate(blocks):

        # Exclude tables and navigation links.
        if block.find_parent(["table", "a"]):
            continue

        # Standard text representation.
        spaced_text = normalize_text(
            block.get_text(" ", strip=True)
        )

        # Preserve original spacing between
        # inline HTML elements.
        joined_text = normalize_text(
            block.get_text("", strip=False)
        )

        if not spaced_text:
            continue

        # Strategy 1: Standard text matching.
        section = identify_section(spaced_text)
        title = spaced_text

        # Strategy 2: Reconstructed heading.
        if section is None:

            section = identify_section(joined_text)

            if section is not None:
                title = joined_text

        # Strategy 3: Explicit HTML section ID.
        if section is None:

            section = identify_section_from_id(block)

            if section is not None:
                title = joined_text

        if section is None:
            continue

        # Exclude nested duplicate headings.
        duplicate = False

        for previous in reversed(headings):

            if previous["section"] != section:
                continue

            if any(
                parent is previous["element"]
                for parent in block.parents
            ):
                duplicate = True
                break

        if duplicate:
            continue

        headings.append({
            "section": section,
            "title": title,
            "block_index": index,
            "element": block,
        })

    return headings


def resolve_section_boundaries(headings):

    section_map = {}

    for index, heading in enumerate(headings):

        section = heading["section"]

        if section not in TARGET_SECTIONS:
            continue

        if index + 1 >= len(headings):
            continue

        next_heading = headings[index + 1]

        candidate = {
            "section": section,
            "title": heading["title"],
            "start_index": heading["block_index"],
            "end_index": next_heading["block_index"],
        }

        candidate["block_span"] = (
            candidate["end_index"]
            - candidate["start_index"]
        )

        if candidate["block_span"] <= 0:
            continue

        existing = section_map.get(section)

        if (
            existing is None
            or candidate["block_span"]
            > existing["block_span"]
        ):
            section_map[section] = candidate

    return section_map
