#!/usr/bin/env python3
"""Regenerate the API section of docs/interfaces.md from the doc comments in src/*.jack."""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
BEGIN = "<!-- BEGIN GENERATED -->"
END = "<!-- END GENERATED -->"
COMMENT = r"/\*\*((?:(?!\*/).)*)\*/"
SUB = re.compile(COMMENT + r"\s*(constructor|function|method)\s+(\w+)\s+(\w+)\s*\(([^)]*)\)", re.S)
ORDER = ["Main", "WorldMap", "ResultScreen", "Battle", "Input",
         "Unit", "UnitTable", "Castle",
         "Renderer", "Sprites", "Anim"]


def clean(text):
    lines = [line.strip().lstrip("*").strip() for line in text.strip().splitlines()]
    return " ".join(line for line in lines if line).replace("|", "\\|")


def main():
    out = []
    for name in ORDER:
        text = (ROOT / "src" / (name + ".jack")).read_text(encoding="utf-8")
        head = re.search(COMMENT + r"\s*class\s+" + name, text, re.S)
        out.append("### " + name + "\n")
        if head:
            out.append(clean(head.group(1)) + "\n")
        out.append("| 種類 | 簽名 | 說明 |")
        out.append("|---|---|---|")
        for doc, kind, ret, fn, params in SUB.findall(text):
            sig = "`%s %s(%s)`" % (ret, fn, " ".join(params.split()))
            out.append("| %s | %s | %s |" % (kind, sig, clean(doc)))
        out.append("")
    path = ROOT / "docs" / "interfaces.md"
    doc = path.read_text(encoding="utf-8")
    start = doc.index(BEGIN) + len(BEGIN)
    stop = doc.index(END)
    path.write_text(doc[:start] + "\n\n" + "\n".join(out) + "\n" + doc[stop:], encoding="utf-8")
    print("updated", path)


if __name__ == "__main__":
    main()
