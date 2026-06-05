import csv
import json
from pathlib import Path

ROOT = Path(__file__).parent.parent
COMPANIES_CSV = ROOT / "challenge" / "data" / "companies.csv"
MOCK_FILE = ROOT / "challenge" / "mocks" / "enrichment_responses.json"
OUTPUT_CSV = ROOT / "solution" / "contacts.csv"

# Role priority: lower number = preferred (from clarifications)
ROLE_PRIORITY = {
    "ap manager": 1,
    "accounts payable": 1,
    "cfo": 2,
    "finance": 2,
    "owner": 3,
    "founder": 3,
    "president": 3,
    "manager": 4,
    "office manager": 4,
    "registered agent": 5,
}

COMMON_NAME_ALIASES = {
    "bob": "robert", "rob": "robert",
    "bill": "william", "will": "william",
    "jim": "james",
    "mike": "michael",
    "dan": "daniel",
    "tom": "thomas",
    "joe": "joseph",
    "dave": "david",
}


def role_rank(role: str | None) -> int:
    if not role:
        return 99
    role_lower = role.lower()
    for key, rank in ROLE_PRIORITY.items():
        if key in role_lower:
            return rank
    return 10


def first_name_canon(first: str) -> str:
    clean = first.lower().rstrip(".")
    return COMMON_NAME_ALIASES.get(clean, clean)


def names_match(a: str | None, b: str | None) -> bool:
    """True if two name strings plausibly refer to the same person."""
    if not a or not b:
        return False
    a_parts = a.strip().split()
    b_parts = b.strip().split()
    if not a_parts or not b_parts:
        return False
    # Exact match
    if a.strip().lower() == b.strip().lower():
        return True
    # Same last name required for all fuzzy checks
    if a_parts[-1].lower() != b_parts[-1].lower():
        return False
    a_first = a_parts[0]
    b_first = b_parts[0]
    # Initial match: "S." vs "Sean"
    if a_first.rstrip(".") == b_first[0] or b_first.rstrip(".") == a_first[0]:
        return True
    # Common alias match
    if first_name_canon(a_first) == first_name_canon(b_first):
        return True
    return False


def names_conflict(a: str | None, b: str | None) -> bool:
    """True if both names are present and clearly refer to different people."""
    if not a or not b:
        return False
    a_parts = a.strip().split()
    b_parts = b.strip().split()
    if len(a_parts) < 2 or len(b_parts) < 2:
        return False
    return a_parts[-1].lower() != b_parts[-1].lower()


def score(registry: dict | None, listing: dict | None, enrichment: dict | None) -> int:
    points = 0

    reg_name = registry.get("name") if registry else None
    reg_role = registry.get("role") if registry else None
    list_name = listing.get("name") if listing else None
    list_phone = listing.get("phone") if listing else None
    enr_email = enrichment.get("email") if enrichment else None
    enr_phone = enrichment.get("phone") if enrichment else None
    enr_conf = enrichment.get("provider_confidence", 0) if enrichment else 0

    # Registry: official filing establishes identity
    if reg_name and reg_role:
        points += 35
    elif reg_name:
        points += 20

    # Listing corroborates registry name
    if list_name and reg_name:
        if names_match(list_name, reg_name):
            points += 20
        elif names_conflict(list_name, reg_name):
            points -= 20  # different people → uncertainty

    # Enrichment adds reachability
    if enr_email:
        points += 15
        if enr_conf >= 80:
            points += 10
        elif enr_conf >= 60:
            points += 5
    if enr_phone:
        points += 10

    # Listing phone as only contact signal
    if list_phone and not enr_email and not enr_phone:
        points += 5

    # Role absent from all sources
    if not reg_role:
        points -= 10

    # Lone enrichment with low provider confidence
    if enrichment and not registry and not listing and enr_conf < 60:
        points -= 15

    return max(0, min(100, points))


def resolve(registry: dict | None, listing: dict | None, enrichment: dict | None) -> tuple:
    """Return (name, role, contact, sources) for the best candidate."""
    name = None
    role = None
    contact = None
    sources = []

    if registry:
        name = registry.get("name")
        role = registry.get("role")
        sources.append(registry["source_url"])

    if listing:
        list_name = listing.get("name")
        if list_name:
            if not name:
                name = list_name
            if listing["source_url"] not in sources:
                sources.append(listing["source_url"])
        elif listing.get("phone") and listing["source_url"] not in sources:
            # listing contributed a phone even without a name
            sources.append(listing["source_url"])

    if enrichment:
        enr_contact = enrichment.get("email") or enrichment.get("phone")
        if enr_contact:
            contact = enr_contact
            if enrichment["source_url"] not in sources:
                sources.append(enrichment["source_url"])

    # Fall back to listing phone if enrichment gave nothing
    if not contact and listing and listing.get("phone"):
        contact = listing["phone"]

    return name, role, contact, sources


def process(company_name: str, mock_data: dict) -> dict:
    providers = mock_data.get(company_name, {})
    registry = providers.get("registry")
    listing = providers.get("listing")
    enrichment = providers.get("enrichment")

    if not providers:
        return {
            "company_name": company_name,
            "contact_name": "",
            "contact_role": "",
            "contact_email_or_phone": "",
            "confidence_score": 0,
            "source": "",
            "needs_human_review": True,
        }

    name, role, contact, sources = resolve(registry, listing, enrichment)
    confidence = score(registry, listing, enrichment)
    needs_review = confidence < 70

    return {
        "company_name": company_name,
        "contact_name": name or "",
        "contact_role": role or "",
        # Withhold contact info below threshold — do not emit uncertain data
        "contact_email_or_phone": contact if not needs_review else "",
        "confidence_score": confidence,
        "source": " | ".join(sources),
        "needs_human_review": needs_review,
    }


def main():
    mock_data = json.loads(MOCK_FILE.read_text())

    with open(COMPANIES_CSV, newline="") as f:
        companies = [row["company_name"] for row in csv.DictReader(f)]

    results = [process(name, mock_data) for name in companies]

    fieldnames = [
        "company_name", "contact_name", "contact_role",
        "contact_email_or_phone", "confidence_score", "source", "needs_human_review",
    ]

    with open(OUTPUT_CSV, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    # Print summary to stdout
    flagged = sum(1 for r in results if r["needs_human_review"])
    found = len(results) - flagged
    print(f"Processed {len(results)} companies: {found} contacts found, {flagged} need human review.")
    print(f"Output written to {OUTPUT_CSV}")


if __name__ == "__main__":
    main()
