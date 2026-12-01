"""
Fail if any text a reader is meant to see in resume.json is missing from the generated PDF.

Dates and addresses are not checked: the PDF formats them differently from the data.
"""

import json
import re
import sys
from pathlib import Path

import pymupdf


def squash(text: str) -> str:
    """
    Keep only letters and digits, so line breaks, hyphenation and typographic quotes do not matter.
    """
    text = (
        re.sub(r"<[^>]+>", "", text)
        .replace("ﬁ", "fi")
        .replace("ﬂ", "fl")
        .replace("ﬀ", "ff")
        .replace("ﬃ", "ffi")
        .replace("ﬄ", "ffl")
    )
    return re.sub(r"[^0-9A-Za-zÀ-ž]+", "", text).lower()


def strings(node, key=""):
    """
    Yield every text value of the CV data that a reader is meant to see.
    """
    skip = {"url", "startDate", "endDate", "date", "theme", "network", "username"}
    if isinstance(node, dict):
        for k, v in node.items():
            if k not in skip:
                yield from strings(v, k)
    elif isinstance(node, list):
        for v in node:
            yield from strings(v, key)
    elif isinstance(node, str) and node.strip():
        yield key, node


data = json.loads(Path(sys.argv[1]).read_text())
document = pymupdf.open(sys.argv[2])
pdf = squash("".join(document[i].get_text() for i in range(document.page_count)))
# A value with no letters or digits squashes to nothing and would always count as present
unchecked = [(k, s) for k, s in strings(data) if not squash(s)]
missing = [(k, s) for k, s in strings(data) if squash(s) and squash(s) not in pdf]
for k, s in unchecked:
    print(f"CANNOT CHECK [{k}]: {s[:90]}")
for k, s in missing:
    print(f"MISSING [{k}]: {s[:90]}")
print(
    f"{sys.argv[2]}: {sum(1 for _ in strings(data))} text values checked, {len(missing)} missing"
)
sys.exit(1 if missing or unchecked else 0)
