import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

root = Path.cwd()
files = [Path("README.md"), *sorted(Path("docs").rglob("*.md"))]
failures = []
for file in files:
    source = file.read_text()
    # Ignore fenced code blocks; this is a lightweight source check, not a renderer.
    source = re.sub(r"(?ms)^\s*```.*?^\s*```[^\n]*", "", source)
    for target in re.findall(r"\[[^\]\n]+\]\(([^\s)]+)\)", source):
        url = urlsplit(target)
        if url.scheme or url.netloc or not url.path:
            continue
        path = (file.parent / unquote(url.path)).resolve()
        if not path.exists() or not path.is_relative_to(root):
            failures.append(f"{file}: {target}")
    print(f"Checked {file}")
if failures:
    raise SystemExit("Invalid relative links:\n" + "\n".join(failures))
