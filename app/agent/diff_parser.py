IGNORED_SUFFIXES = (".lock", "package-lock.json", ".min.js", ".min.css")


def parse_diff(raw_diff: str) -> list[dict]:
    """Split a raw git diff into per-file dicts and skip noisy/generated files."""
    files: list[dict] = []

    for chunk in raw_diff.split("diff --git "):
        if not chunk.strip():
            continue

        lines = chunk.splitlines()
        first_line_parts = lines[0].split()
        if len(first_line_parts) < 2:
            continue

        path = first_line_parts[1].removeprefix("b/")
        if path.endswith(IGNORED_SUFFIXES):
            continue

        files.append({"path": path, "content": "\n".join(lines[1:])})

    return files
