from pydantic import ValidationError

FIELD_MESSAGES = {
    "missing": "Dit veld is verplicht",
    "string_too_short": "Minimaal {min_length} tekens",
    "string_too_long": "Maximaal {max_length} tekens",
    "enum": "Kies een optie",
    "less_than_equal": "Maximaal {le}",
    "greater_than": "Moet groter zijn dan {gt}",
    "decimal_parsing": "Voer een geldig bedrag in, bijvoorbeeld 24,95",
    "decimal_max_places": "Maximaal 2 cijfers achter de komma",
}


def form_errors(error: ValidationError) -> dict[str, str]:
    errors: dict[str, str] = {}
    for item in error.errors():
        field = str(item["loc"][0]) if item["loc"] else "form"
        if field in errors:
            continue
        if field == "email" and item["type"] != "missing":
            errors[field] = "Ongeldig e-mailadres"
        elif item["type"] == "value_error":
            errors[field] = str(item["ctx"]["error"])
        elif item["type"] in FIELD_MESSAGES:
            errors[field] = FIELD_MESSAGES[item["type"]].format(**item.get("ctx", {}))
        else:
            errors[field] = "Ongeldige waarde"
    return errors


def safe_next(url: str | None) -> str:
    if url and url.startswith("/") and not url.startswith("//"):
        return url
    return "/"