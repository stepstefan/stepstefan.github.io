"""
Generate a LaTeX CV from the site's resume.json, so the PDF and the site share one source.
"""

import json
import re
import sys
from html.entities import html5
from pathlib import Path

SITE = "https://stepstefan.github.io"
MONTHS = [
    "Jan",
    "Feb",
    "Mar",
    "Apr",
    "May",
    "Jun",
    "Jul",
    "Aug",
    "Sep",
    "Oct",
    "Nov",
    "Dec",
]

SPECIAL = {
    "&": r"\&",
    "%": r"\%",
    "$": r"\$",
    "#": r"\#",
    "_": r"\_",
    "{": r"\{",
    "}": r"\}",
    "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
    "\\": r"\textbackslash{}",
    "–": "--",
    "—": "---",
    "’": "'",
    "·": r"\textperiodcentered{}",
}


def has_markup(text: str) -> bool:
    """
    Tell whether text holds an HTML tag or a real HTML entity. A bare '<' or '&', as in
    'a < b' or 'R&D', is plain text.
    """
    if re.search(r"</?[A-Za-z][A-Za-z0-9-]*(\s[^<>]*)?/?>", text):
        return True
    for entity in re.finditer(r"&(#\d+|#[xX][0-9A-Fa-f]+|[A-Za-z][A-Za-z0-9]*);", text):
        if entity.group(1).startswith("#") or entity.group(1) + ";" in html5:
            return True
    return False


def esc(text: str) -> str:
    """
    Escape plain text for LaTeX. Markup other than a plain link is refused, because the
    website would render it while the PDF would print it literally.
    """
    if has_markup(text):
        raise ValueError(
            f"resume.json holds markup the PDF cannot show: {text!r}. Only plain links written as "
            '<a href="...">text</a> are supported. Remove the markup, or teach rich() in '
            "tools/cv/resume_to_tex.py to convert it."
        )
    return "".join(SPECIAL.get(ch, ch) for ch in text)


def url(u: str) -> str:
    """
    Make site-relative addresses absolute and escape the characters hyperref cannot take raw.
    """
    if u.startswith("/"):
        u = SITE + u
    return u.replace("%", r"\%").replace("#", r"\#").replace("_", r"\_")


def rich(text: str) -> str:
    """
    Escape text that may contain HTML links, turning each link into an underlined \\href.
    """
    out, pos = [], 0
    for m in re.finditer(r'<a href="([^"]+)">(.*?)</a>', text):
        out.append(esc(text[pos : m.start()]))
        out.append(rf"\cvlink{{{url(m.group(1))}}}{{{esc(m.group(2))}}}")
        pos = m.end()
    out.append(esc(text[pos:]))
    return "".join(out)


def date(d: str) -> str:
    """
    Format '2021-11' as 'Nov 2021'; pass years through. An empty date means 'Present', as on the site.
    """
    if not d or d == "Present":
        return "Present"
    parts = d.split("-")
    if len(parts) == 1:
        return parts[0]
    month = int(parts[1])
    if not 1 <= month <= 12:
        raise ValueError(f"resume.json holds a date with an impossible month: {d!r}")
    return f"{MONTHS[month - 1]} {parts[0]}"


def period(start: str, end: str) -> str:
    """
    Format a date range such as 'Nov 2021 -- Present'. A missing end date reads as 'Present'.
    """
    return f"{date(start)} -- {date(end)}"


def newest_first(entries: list[dict], key: str) -> list[dict]:
    """
    Order entries as the site's templates do (Liquid 'sort | reverse'): newest first, and
    entries with the same date in reverse file order.
    """
    # Not sorted(..., reverse=True): that keeps tied entries in file order, unlike the site
    ordered = sorted(entries, key=lambda entry: entry[key])
    ordered.reverse()
    return ordered


def build(r: dict) -> str:
    """
    Build the LaTeX body of the CV.
    """
    b: dict = r["basics"]
    L: list[str] = []
    prof = {p["network"]: p for p in b["profiles"]}
    line1 = esc(f"{b['location']['city']}, {b['location']['country']}")
    line2 = [
        rf"\href{{mailto:{url(b['email'])}}}{{{esc(b['email'])}}}",
        rf"\href{{{SITE}}}{{{esc(re.sub(r'^https?://', '', SITE))}}}",
    ]
    line3 = []
    for net in ("LinkedIn", "GitHub"):
        if net in prof:
            shown = re.sub(r"^https?://(www\.)?", "", prof[net]["url"])
            line3.append(rf"\href{{{url(prof[net]['url'])}}}{{{esc(shown)}}}")
    sep = r" \cvsep "
    L.append(
        rf"\cvheader{{{esc(b['name'])}}}{{{esc(b['label'])}}}{{{line1}}}{{{sep.join(line2)}}}{{{sep.join(line3)}}}"
    )
    L.append(rf"\cvsummary{{{rich(b['summary'])}}}")

    L.append(r"\section{Experience}")
    for w in newest_first(r["work"], "startDate"):
        periods = w.get("periods") or [
            {"startDate": w["startDate"], "endDate": w["endDate"]}
        ]
        dates = r" \\ ".join(
            period(p["startDate"], p["endDate"])
            for p in newest_first(periods, "startDate")
        )
        org = (
            rf"\href{{{url(w['url'])}}}{{{esc(w['name'])}}}"
            if w.get("url")
            else esc(w["name"])
        )
        L.append(rf"\cventry{{{esc(w['position'])}}}{{{org}}}{{{dates}}}")
        if w.get("summary"):
            L.append(rf"\cvnote{{{rich(w['summary'])}}}")
        for pr in w.get("projects", []):
            L.append(rf"\cvproject{{{esc(pr['name'])}}}")
            L.append(r"\begin{cvitems}")
            L += [rf"  \item {rich(h)}" for h in pr.get("highlights", [])]
            L.append(r"\end{cvitems}")

    L.append(r"\section{Education}")
    for e in newest_first(r["education"], "startDate"):
        org = (
            rf"\href{{{url(e['url'])}}}{{{esc(e['institution'])}}}"
            if e.get("url")
            else esc(e["institution"])
        )
        L.append(
            rf"\cventry{{{esc(e['studyType'] + ', ' + e['area'])}}}{{{org}}}{{{period(e['startDate'], e['endDate'])}}}"
        )
        if e.get("summary"):
            L.append(rf"\cvnote{{{rich(e['summary'])}}}")
        if e.get("score"):
            L.append(rf"\cvnote{{GPA {esc(e['score'])}}}")
        if e.get("thesis"):
            links = "".join(
                rf" \cvsep \cvlink{{{url(l['url'])}}}{{{esc(l['label'])}}}"
                for l in e.get("links", [])
            )
            L.append(rf"\cvnoteragged{{Thesis: {esc(e['thesis'])}{links}}}")
        if e.get("thesisSummary"):
            L.append(rf"\cvnote{{{rich(e['thesisSummary'])}}}")

    L.append(r"\section{Teaching and community}")
    for v in newest_first(r["volunteer"], "startDate"):
        org = (
            rf"\href{{{url(v['url'])}}}{{{esc(v['organization'])}}}"
            if v.get("url")
            else esc(v["organization"])
        )
        L.append(
            rf"\cventry{{{esc(v['position'])}}}{{{org}}}{{{period(v['startDate'], v['endDate'])}}}"
        )
        if v.get("summary"):
            L.append(rf"\cvnote{{{rich(v['summary'])}}}")

    L.append(r"\section{Talks and events}")
    for t in newest_first(r["talks"], "date"):
        where = (
            f"{date(t['date'])}, {esc(t.get('location', ''))}"
            if t.get("location")
            else date(t["date"])
        )
        extra = "".join(
            rf" \cvsep \cvlink{{{url(l['url'])}}}{{{esc(l['label'])}}}"
            for l in t.get("links", [])
        )
        if t.get("title"):
            org = rf"\href{{{url(t['url'])}}}{{{esc(t['name'])}}}" + extra
            L.append(rf"\cventry{{{esc(t['title'])}}}{{{org}}}{{{where}}}")
            if t.get("summary"):
                L.append(rf"\cvnote{{{rich(t['summary'])}}}")
        else:
            L.append(rf"\cventryplain{{{esc(t['name'])}}}{{{where}}}")
            site = (
                rf" \cvlink{{{url(t['url'])}}}{{Event website}}" if t.get("url") else ""
            )
            L.append(rf"\cvnote{{{rich(t.get('summary', ''))}{site}{extra}}}")

    L.append(r"\section{Skills}")
    L.append(r"\begin{cvtable}")
    for s in r["skills"]:
        L.append(
            rf"  \textbf{{{esc(s['name'])}}} & {esc(' · '.join(s['keywords']))} \\"
        )
    L.append(r"\end{cvtable}")

    L.append(r"\section{Spoken languages}")
    L.append(r"\begin{cvtable}")
    for l in r["languages"]:
        L.append(rf"  \textbf{{{esc(l['language'])}}} & {esc(l['fluency'])} \\")
    L.append(r"\end{cvtable}")
    return "\n".join(L)


def main() -> None:
    """
    Usage: resume_to_tex.py RESUME_JSON TEMPLATE OUTPUT_TEX UPDATED
    """
    resume, template, output, updated = (
        Path(sys.argv[1]),
        Path(sys.argv[2]),
        Path(sys.argv[3]),
        sys.argv[4],
    )
    data = json.loads(resume.read_text())
    text = (
        template.read_text()
        .replace("%%BODY%%", build(data))
        .replace("%%NAME%%", data["basics"]["name"])
        .replace("%%UPDATED%%", updated)
    )
    output.write_text(text)


if __name__ == "__main__":
    main()
