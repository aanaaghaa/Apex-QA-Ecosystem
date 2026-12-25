from bs4 import BeautifulSoup
from ..state import QAState
from ..config import NOISY_TAGS, MAX_REPEATED_CARDS, CARD_SELECTORS

def audit_compression_node(state: QAState) -> dict:
    raw_soup = BeautifulSoup(state["raw_html"], "html.parser")
    comp_soup = BeautifulSoup(state["compressed_dom"], "html.parser")

    # Use the exact same exclusions as compress_dom_node
    for tag in raw_soup(NOISY_TAGS):
        tag.decompose()
    raw_cards = raw_soup.select(CARD_SELECTORS)
    if len(raw_cards) > MAX_REPEATED_CARDS:
        for extra_card in raw_cards[MAX_REPEATED_CARDS:]:
            extra_card.decompose()

    missing = []

    if len(comp_soup.find_all(["input", "button", "select", "textarea", "a"])) < 3:
        missing.append("Page appears unhydrated (fewer than 3 interactive elements captured)")


    raw_datatests = {el.get("data-test") for el in raw_soup.find_all(attrs={"data-test": True})}
    comp_datatests = {el.get("data-test") for el in comp_soup.find_all(attrs={"data-test": True})}
    if dropped := (raw_datatests - comp_datatests):
        missing.append(f"Dropped data-test: {', '.join(sorted(dropped))}")

    for tag in ["input", "button", "select", "textarea", "a"]:
        diff = len(raw_soup.find_all(tag)) - len(comp_soup.find_all(tag))
        if diff > 0:
            missing.append(f"Lost {diff} <{tag}> elements")

    raw_ids = {el.get("id") for el in raw_soup.find_all(["input", "select", "textarea"], id=True)}
    comp_ids = {el.get("id") for el in comp_soup.find_all(["input", "select", "textarea"], id=True)}
    if dropped_ids := (raw_ids - comp_ids):
        missing.append(f"Dropped form IDs: {', '.join(sorted(dropped_ids))}")

        # 4. Check that validation error boxes survived compression
    raw_errors = len(raw_soup.select(".invalid-feedback, .alert-danger, [role='alert']"))
    comp_errors = len(comp_soup.select(".invalid-feedback, .alert-danger, [role='alert']"))
    if comp_errors < raw_errors:
        missing.append(f"Lost {raw_errors - comp_errors} validation/alert error containers")

    audit_passed = len(missing) == 0
    return {
        "audit_passed": audit_passed,
        "missing_elements": missing,
        "audit_feedback": "All interactive elements, links, and locators preserved." if audit_passed else "; ".join(missing)
    }
