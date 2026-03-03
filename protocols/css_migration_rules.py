"""
CSS migration rules — enforced by Agent 03 (Frontend UI).
Prevents global style leaks and ensures correct scoping after migration.
"""

RULES = {
    "C1": {
        "id": "C1",
        "description": "All component styles must be locally scoped after migration.",
        "detail": "When migrating Styled Components → CSS Modules, ensure every className is a module reference (styles.foo), not a global string.",
        "fix": "Replace: className='button-primary' → className={styles['button-primary']}",
        "severity": "HIGH",
    },
    "C2": {
        "id": "C2",
        "description": "Global style resets and base styles must remain in a single global stylesheet.",
        "detail": "Do not break up global.css / global.scss into component-scoped files unless those styles are truly component-specific.",
        "fix": "Keep resets, typography, and CSS custom properties in globals.css; import once at app root.",
        "severity": "MEDIUM",
    },
    "C3": {
        "id": "C3",
        "description": "CSS custom properties (variables) defined in :root must be preserved.",
        "fix": "Migrate theme tokens to :root in globals.css. If moving to a design token system, generate the equivalent :root block.",
        "severity": "HIGH",
    },
    "C4": {
        "id": "C4",
        "description": "Media queries must be preserved exactly.",
        "detail": "Breakpoints from the source must map to identical pixel values in the target.",
        "fix": "Document all breakpoints in a tokens file and reference them consistently.",
        "severity": "HIGH",
    },
    "C5": {
        "id": "C5",
        "description": "Dynamic styles that depended on JS props (Styled Components) must be converted to data-attributes or CSS custom properties.",
        "example": "const Button = styled.button`color: ${p => p.primary ? 'blue' : 'gray'}` → use data-variant attribute + CSS attribute selector.",
        "fix": "Use data-* attributes or CSS custom properties to pass dynamic values from JS to CSS Modules.",
        "severity": "MEDIUM",
    },
    "C6": {
        "id": "C6",
        "description": "No inline styles for visual layout. Inline styles are acceptable only for truly dynamic values (e.g. chart dimensions).",
        "severity": "LOW",
    },
}

# Tailwind v2 → v3 class rename map (most common breaking changes)
TAILWIND_V2_TO_V3_CLASS_MAP = {
    "overflow-clip": "overflow-hidden",
    "flex-grow": "grow",
    "flex-shrink": "shrink",
    "flex-grow-0": "grow-0",
    "flex-shrink-0": "shrink-0",
    "transform": "",       # removed as standalone — transform is now always on
    "filter": "",          # same
    "backdrop-filter": "", # same
    "decoration-slice": "box-decoration-slice",
    "decoration-clone": "box-decoration-clone",
    "origin-center": "origin-center",  # unchanged
    "placeholder-opacity-0": "placeholder:opacity-0",
    "divide-opacity-0": "divide-opacity-0",
}

MUI_V4_TO_V5_IMPORT_MAP = {
    "@material-ui/core": "@mui/material",
    "@material-ui/icons": "@mui/icons-material",
    "@material-ui/lab": "@mui/lab",
    "@material-ui/styles": "@mui/styles",
    "makeStyles": "Use sx prop or styled() from @mui/material instead",
    "createMuiTheme": "createTheme",
    "withStyles": "styled() from @mui/material",
}


def as_prompt_context() -> str:
    lines = ["=== CSS MIGRATION RULES (enforce all) ==="]
    for rule in RULES.values():
        lines.append(f"[{rule['id']}] {rule['description']}")
        if "fix" in rule:
            lines.append(f"    Fix: {rule['fix']}")
    return "\n".join(lines)
