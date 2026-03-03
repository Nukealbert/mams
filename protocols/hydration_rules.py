"""
Hydration rules — enforced by Agent 02 (Frontend Logic) and Agent 03 (Frontend UI).
These rules prevent SSR/client hydration mismatches.
"""

BROWSER_APIS_FORBIDDEN_IN_RENDER = [
    "window",
    "document",
    "navigator",
    "localStorage",
    "sessionStorage",
    "indexedDB",
    "location",
    "history",
    "screen",
    "crypto",
]

SUPPRESS_HYDRATION_ALLOWED_FOR = [
    "timestamp",
    "locale-date",
    "locale-currency",
    "user-timezone",
]

SSR_SAFE_DEFAULTS = {
    "viewport": {"width": 1024, "height": 768},
    "theme": "light",
    "isAuthenticated": False,
    "locale": "en-US",
}

RULES = {
    "H1": {
        "id": "H1",
        "description": "No browser API access in the render path.",
        "forbidden": BROWSER_APIS_FORBIDDEN_IN_RENDER,
        "fix": "Wrap browser API access in useEffect() or check typeof window !== 'undefined'.",
        "severity": "CRITICAL",
    },
    "H2": {
        "id": "H2",
        "description": "Random or non-deterministic values must not be used directly in render.",
        "examples": ["Math.random()", "Date.now()", "new Date()"],
        "fix": "Move non-deterministic calls to useEffect or useMemo with stable deps.",
        "severity": "CRITICAL",
    },
    "H3": {
        "id": "H3",
        "description": "All browser-dependent state must initialize to SSR-safe defaults.",
        "ssr_safe_defaults": SSR_SAFE_DEFAULTS,
        "fix": "Use SSR_SAFE_DEFAULTS as initialState; update in useEffect after mount.",
        "severity": "HIGH",
    },
    "H4": {
        "id": "H4",
        "description": "suppressHydrationWarning is only allowed for timestamps and locale-specific content.",
        "allowed_for": SUPPRESS_HYDRATION_ALLOWED_FOR,
        "fix": "Remove suppressHydrationWarning from non-approved elements.",
        "severity": "MEDIUM",
    },
    "H5": {
        "id": "H5",
        "description": "Dynamic imports that use browser APIs must use ssr: false.",
        "fix": "Use: const Comp = dynamic(() => import('./Comp'), { ssr: false })",
        "severity": "HIGH",
    },
}


def as_prompt_context() -> str:
    """Returns a formatted string for inclusion in agent system prompts."""
    lines = ["=== HYDRATION RULES (enforce all) ==="]
    for rule in RULES.values():
        lines.append(f"[{rule['id']}] {rule['description']}")
        lines.append(f"    Fix: {rule['fix']}")
    return "\n".join(lines)
