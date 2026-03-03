"""
API contract rules — enforced by Agent 05 (Backend API) and Agent 07 (Aggregator).
These rules ensure the migrated API is fully backwards-compatible.
"""

SCHEMA_CHANGES_ALLOWED = [
    "ADD_OPTIONAL_FIELD",
    "ADD_OPTIONAL_HEADER",
    "ADD_NEW_ENDPOINT",
]

SCHEMA_CHANGES_FORBIDDEN = [
    "REMOVE_FIELD",
    "CHANGE_FIELD_TYPE",
    "MAKE_OPTIONAL_REQUIRED",
    "CHANGE_STATUS_CODE",
    "REMOVE_ENDPOINT",
    "CHANGE_HTTP_METHOD",
    "REMOVE_HEADER",
]

RESPONSE_TIME_REGRESSION_THRESHOLD_PERCENT = 20

RULES = {
    "A1": {
        "id": "A1",
        "description": "Response schema additions are OK; removals and type changes are NOT.",
        "allowed": SCHEMA_CHANGES_ALLOWED,
        "forbidden": SCHEMA_CHANGES_FORBIDDEN,
        "severity": "CRITICAL",
    },
    "A2": {
        "id": "A2",
        "description": "HTTP status codes are part of the contract — zero drift allowed.",
        "fix": "Ensure every endpoint returns the same status codes as the pre-migration contract.",
        "severity": "CRITICAL",
    },
    "A3": {
        "id": "A3",
        "description": "Error response codes (e.g. USER_NOT_FOUND) are part of the contract — zero drift.",
        "fix": "Preserve all error.code string values exactly as they appear in pre-migration-api-contract.json.",
        "severity": "CRITICAL",
    },
    "A4": {
        "id": "A4",
        "description": f"Response time must not regress by more than {RESPONSE_TIME_REGRESSION_THRESHOLD_PERCENT}%.",
        "fix": "Profile the new implementation; optimize DB queries and serialization if needed.",
        "severity": "HIGH",
    },
    "A5": {
        "id": "A5",
        "description": "All required request headers documented in the contract must still be accepted.",
        "severity": "HIGH",
    },
}


def as_prompt_context() -> str:
    lines = ["=== API CONTRACT RULES (enforce all) ==="]
    for rule in RULES.values():
        lines.append(f"[{rule['id']}] {rule['description']}")
        if "fix" in rule:
            lines.append(f"    Fix: {rule['fix']}")
    return "\n".join(lines)
