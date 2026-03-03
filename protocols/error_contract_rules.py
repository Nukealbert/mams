"""
Error contract rules — enforced by Agent 04 (Backend Logic) and Agent 05 (Backend API).
Error shapes and codes are part of the API contract and must not drift.
"""

RULES = {
    "E1": {
        "id": "E1",
        "description": "Error response shape must be preserved exactly.",
        "required_fields": ["error", "code"],
        "optional_fields": ["details", "stack", "requestId", "timestamp"],
        "fix": "Ensure every error handler returns { error: string, code: string } at minimum.",
        "severity": "CRITICAL",
    },
    "E2": {
        "id": "E2",
        "description": "Error code strings (e.g. USER_NOT_FOUND) must not change.",
        "fix": "Map all error codes from pre-migration-api-contract.json and verify each exists in the new codebase.",
        "severity": "CRITICAL",
    },
    "E3": {
        "id": "E3",
        "description": "HTTP status codes for error responses must not change.",
        "fix": "Audit every error throw/reply in the migrated backend against the API contract snapshot.",
        "severity": "CRITICAL",
    },
    "E4": {
        "id": "E4",
        "description": "Validation errors must still use 400 and include field-level details.",
        "fix": "Fastify's built-in schema validation returns 400 by default — add custom serializerCompiler if you need custom error shapes.",
        "severity": "HIGH",
    },
    "E5": {
        "id": "E5",
        "description": "Unhandled errors must be caught by a global error handler and must NOT leak stack traces to clients in production.",
        "fix": "fastify.setErrorHandler((error, request, reply) => { ... }) — inspect NODE_ENV before including stack.",
        "severity": "HIGH",
    },
}

# Standard error shape that all responses must conform to
STANDARD_ERROR_SHAPE = {
    "type": "object",
    "required": ["error", "code"],
    "properties": {
        "error": {"type": "string", "description": "Human-readable error message"},
        "code": {"type": "string", "description": "Machine-readable error code (UPPER_SNAKE_CASE)"},
        "details": {"type": "object", "description": "Optional field-level validation details"},
        "requestId": {"type": "string", "description": "Optional request ID for tracing"},
    },
}


def as_prompt_context() -> str:
    lines = ["=== ERROR CONTRACT RULES (enforce all) ==="]
    for rule in RULES.values():
        lines.append(f"[{rule['id']}] {rule['description']}")
        if "fix" in rule:
            lines.append(f"    Fix: {rule['fix']}")
    return "\n".join(lines)
