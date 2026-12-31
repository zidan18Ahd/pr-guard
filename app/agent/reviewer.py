"""Free mock reviewer & critic filter for Phase 3 testing.

Using simple rules lets you test the full LangGraph + RabbitMQ + DB pipeline
for $0. Later, swap `review_files()` / `filter_findings()` with a real LLM call.
"""

RULES = [
    ("password =", "high", "security", "Possible hardcoded password assignment."),
    ("eval(", "high", "security", "Avoid eval(); it allows arbitrary code execution."),
    ("SELECT ", "medium", "security", "Check for SQL injection if using string formatting."),
    ("except:", "medium", "bug", "Bare except hides real errors; catch a specific exception."),
    ("TODO", "low", "style", "Leftover TODO comment found in diff."),
    ("print(", "low", "style", "Debug print() found; consider structured logging."),
]


def review_files(files: list[dict]) -> list[dict]:
    """Inspect only added lines ('+') and emit draft findings."""
    findings: list[dict] = []

    for file in files:
        path = file["path"]
        for line_no, line in enumerate(file["content"].splitlines(), start=1):
            if not line.startswith("+") or line.startswith("+++"):
                continue

            code_line = line[1:]
            for needle, severity, category, message in RULES:
                if needle in code_line:
                    # Extra check: flag SELECT only when interpolated with f-string or +
                    if needle == "SELECT " and ("f\"" not in code_line and "f'" not in code_line and "+" not in code_line):
                        continue

                    findings.append(
                        {
                            "file": path,
                            "line": line_no,
                            "severity": severity,
                            "category": category,
                            "message": message,
                        }
                    )

    return findings


def filter_findings(draft_findings: list[dict]) -> list[dict]:
    """Critic step: drop noisy low-severity items so PR comments stay high-signal."""
    return [f for f in draft_findings if f["severity"] in ("high", "medium")]
