"""Small hand-built PDFs for tests: just the objects a PDF reader needs, no library."""
from __future__ import annotations

ANTET = [
    "Nr", "Raion", "Localitate", "Institutia", "Total candidati", "Candidati promovati",
    "Candidati respinsi", "Rata de promovare", "Media pe examen", "Media pe anii de liceu", "Diferenta",
]

_X0, _SUS, _LATIME_COLOANA, _INALTIME_RAND = 20, 560, 72, 18


def _asambleaza(obiecte: list[bytes]) -> bytes:
    pdf = bytearray(b"%PDF-1.4\n")
    pozitii = []
    for numar, corp in enumerate(obiecte, start=1):
        pozitii.append(len(pdf))
        pdf += f"{numar} 0 obj\n".encode() + corp + b"\nendobj\n"
    xref = len(pdf)
    pdf += f"xref\n0 {len(obiecte) + 1}\n".encode() + b"0000000000 65535 f \n"
    for pozitie in pozitii:
        pdf += f"{pozitie:010d} 00000 n \n".encode()
    pdf += f"trailer\n<< /Size {len(obiecte) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return bytes(pdf)


def pdf_cu_pagini(continuturi: list[bytes]) -> bytes:
    """One page per content stream. Objects: 1 catalog, 2 page tree, 3 font, then page/content pairs."""
    copii = " ".join(f"{4 + 2 * i} 0 R" for i in range(len(continuturi)))
    obiecte = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        f"<< /Type /Pages /Kids [{copii}] /Count {len(continuturi)} >>".encode(),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    for i, continut in enumerate(continuturi):
        obiecte.append(
            (
                "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 842 595] "
                f"/Resources << /Font << /F1 3 0 R >> >> /Contents {5 + 2 * i} 0 R >>"
            ).encode()
        )
        obiecte.append(b"<< /Length %d >>\nstream\n" % len(continut) + continut + b"\nendstream")
    return _asambleaza(obiecte)


def pdf_gol(pagini: int = 1) -> bytes:
    return pdf_cu_pagini([b""] * pagini)


def _tabel(randuri: list[list[str]]) -> bytes:
    coloane = len(randuri[0])
    dreapta = _X0 + coloane * _LATIME_COLOANA
    jos = _SUS - len(randuri) * _INALTIME_RAND
    operatii = ["0.5 w"]
    for r in range(len(randuri) + 1):
        y = _SUS - r * _INALTIME_RAND
        operatii.append(f"{_X0} {y} m {dreapta} {y} l S")
    for c in range(coloane + 1):
        x = _X0 + c * _LATIME_COLOANA
        operatii.append(f"{x} {_SUS} m {x} {jos} l S")
    for r, rand in enumerate(randuri):
        for c, text in enumerate(rand):
            x = _X0 + c * _LATIME_COLOANA + 2
            y = _SUS - (r + 1) * _INALTIME_RAND + 6
            operatii.append(f"BT /F1 5 Tf {x} {y} Td ({text}) Tj ET")
    return "\n".join(operatii).encode("latin-1")


def pdf_cu_tabel(randuri: list[list[str]], *, antet: list[str] = ANTET) -> bytes:
    """A one-page report: a ruled table with the ANCE header and the given rows (ASCII only)."""
    return pdf_cu_pagini([_tabel([antet, *randuri])])


def rand_raport(nr: int, denumire: str, *, candidati: int = 50, promovati: int = 40) -> list[str]:
    respinsi = candidati - promovati
    rata = f"{promovati / candidati * 100:.2f}".replace(".", ",")
    return [str(nr), "CHISINAU", "CHISINAU", denumire, str(candidati), str(promovati), str(respinsi),
            rata, "7,50", "8,00", "0,50"]
