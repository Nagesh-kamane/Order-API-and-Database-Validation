"""Regenerate the offline dashboard from the project files."""

import json
from pathlib import Path


def read(name):
    return Path(name).read_text(encoding="utf8")


def encode(obj):
    return json.dumps(obj).replace("<", r"\u003c")


html = read("template.html")
results = json.loads(read("api_results.json"))
html = html.replace("/*API*/[]", encode(results))
Path("index.html").write_text(html, encoding="utf8")
