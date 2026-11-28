import html
import os
import posixpath
import subprocess
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

from markdown_it import MarkdownIt

out = Path("tmp/assurance/documentation")
out.mkdir(parents=True, exist_ok=True)
md = MarkdownIt("commonmark", {"html": False}).enable("table")
style = "body{font:16px/1.6 system-ui;max-width:850px;margin:40px auto;padding:0 20px;color:#20242c}pre{overflow:auto;background:#f1f3f5;padding:16px}table{border-collapse:collapse}td,th{border:1px solid #ddd;padding:8px}a{color:#245ca5}code{overflow-wrap:anywhere}"
def page(title, body):
    return f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>{html.escape(title)}</title><style>{style}</style><main>{body}</main></html>'

def git(*args):
    return subprocess.check_output(["git", *args], text=True)

def paths_at(ref):
    return {p for p in git("ls-tree", "-r", "--name-only", ref).splitlines()
            if p == "README.md" or (p.startswith("docs/") and p.endswith(".md"))}

def render(ref, version, paths):
    for name in sorted(paths):
        source = git("show", f"{ref}:{name}")
        tokens = md.parse(source)
        for token in tokens:
            for child in token.children or []:
                if child.type != "link_open":
                    continue
                href = child.attrGet("href") or ""
                u = urlsplit(href)
                if not u.scheme and not u.netloc and u.path.endswith(".md"):
                    target = posixpath.normpath(posixpath.join(posixpath.dirname(name), u.path))
                    if target in paths:
                        child.attrSet("href", urlunsplit(("", "", u.path[:-3] + ".html", u.query, u.fragment)))
        destination = out / version / Path(name).with_suffix(".html")
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(page(name, md.renderer.render(tokens, md.options, {})))

head = paths_at("HEAD")
base_sha = os.environ.get("BASE_SHA")
base = paths_at(base_sha) if base_sha else set()
render("HEAD", "after", head)
if base_sha:
    render(base_sha, "before", base)
rows = []
for name in sorted(head | base):
    status = ("added" if name not in base else "removed" if name not in head else
              "modified" if git("show", f"{base_sha}:{name}") != git("show", f"HEAD:{name}") else "unchanged") if base_sha else "current"
    target = html.escape(str(Path(name).with_suffix(".html")), quote=True)
    before = f'<a href="before/{target}">Before</a>' if name in base else "-"
    after = f'<a href="after/{target}">After</a>' if name in head else "-"
    rows.append(f"<tr><td>{html.escape(name)}</td><td>{status}</td><td>{before}</td><td>{after}</td></tr>")
body = "<h1>Documentation preview</h1><p>Rendered Markdown pages for review. Open before and after versions to compare. Not a pixel diff or a hosted site.</p>"
body += "<table><thead><tr><th>Page</th><th>Change</th><th>Base</th><th>Head</th></tr></thead><tbody>" + "".join(rows) + "</tbody></table>"
(out / "index.html").write_text(page("Documentation preview", body))
print(f"Documentation preview: {len(head)} current pages, {len(base)} base pages.")
if not head:
    raise SystemExit("No documentation pages rendered")
