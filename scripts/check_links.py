#!/usr/bin/env python3
"""Check relative links and #anchors in the repo's Markdown files. No network, no dependencies.

    python3 scripts/check_links.py
"""
from __future__ import annotations

import re
import subprocess
import sys
import unicodedata
from pathlib import Path
from urllib.parse import unquote

RADACINA = Path(__file__).resolve().parent.parent
LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)|(?:src|srcset|href)=\"([^\"]+)\"|!\[[^\]]*\]\(([^)\s]+)\)")
TITLU = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
COD = re.compile(r"^(```|~~~)")


def fisiere_md() -> list[Path]:
    iesire = subprocess.run(
        ["git", "ls-files", "*.md"], cwd=RADACINA, capture_output=True, text=True, check=True
    ).stdout
    return [RADACINA / p for p in iesire.split()]


def ancora(titlu: str) -> str:
    """GitHub's heading slug: lower case, punctuation dropped, spaces to hyphens."""
    titlu = re.sub(r"`|\*\*|\*|_{2}", "", titlu)
    titlu = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", titlu)
    iesire = []
    for c in titlu.lower():
        if c in " -":
            iesire.append("-" if c == " " else c)
        elif c == "_" or unicodedata.category(c)[0] in "LN":
            iesire.append(c)
    return "".join(iesire)


def ancore(cale: Path) -> set[str]:
    gasite: dict[str, int] = {}
    rezultat = set()
    in_cod = False
    for linie in cale.read_text(encoding="utf-8").splitlines():
        if COD.match(linie.strip()):
            in_cod = not in_cod
            continue
        m = None if in_cod else TITLU.match(linie)
        if m:
            baza = ancora(m.group(2))
            n = gasite.get(baza, 0)
            rezultat.add(baza if n == 0 else f"{baza}-{n}")
            gasite[baza] = n + 1
    return rezultat


def linkuri(cale: Path) -> list[tuple[int, str]]:
    rezultat = []
    in_cod = False
    for nr, linie in enumerate(cale.read_text(encoding="utf-8").splitlines(), 1):
        if COD.match(linie.strip()):
            in_cod = not in_cod
            continue
        if in_cod:
            continue
        linie = re.sub(r"`[^`]*`", "", linie)
        for m in LINK.finditer(linie):
            rezultat.append((nr, next(g for g in m.groups() if g)))
    return rezultat


def main() -> int:
    erori = []
    for md in fisiere_md():
        for nr, tinta in linkuri(md):
            if re.match(r"^[a-z][a-z0-9+.-]*:", tinta):  # http:, https:, mailto:
                continue
            cale, _, frag = tinta.partition("#")
            destinatie = (md.parent / unquote(cale)).resolve() if cale else md
            unde = f"{md.relative_to(RADACINA)}:{nr}"
            if not destinatie.exists():
                erori.append(f"{unde}: nu există {tinta}")
            elif frag and destinatie.suffix == ".md" and unquote(frag) not in ancore(destinatie):
                erori.append(f"{unde}: lipsește ancora #{frag} în {destinatie.relative_to(RADACINA)}")
    for e in erori:
        print(e)
    print(f"{len(erori)} linkuri stricate" if erori else "Toate linkurile relative merg.")
    return 1 if erori else 0


if __name__ == "__main__":
    sys.exit(main())
