"""Uploaded reports on disk: kept once, named after their SHA-256, outside anything that is served."""
from __future__ import annotations

import hashlib
import tempfile
from pathlib import Path
from typing import BinaryIO, NamedTuple

LIMITA_OCTETI = 20 * 1024 * 1024
_SEMNATURA = b"%PDF-"
_BUCATA = 64 * 1024


class NuEstePdf(Exception):
    """The content does not start like a PDF, whatever the file is called."""


class DocumentPreaMare(Exception):
    """More bytes than LIMITA_OCTETI."""


class DocumentStocat(NamedTuple):
    amprenta: bytes
    cale: Path
    octeti: int


def stocheaza_document(flux: BinaryIO, *, director: Path) -> DocumentStocat:
    """One pass over the stream: check the signature, count, hash and write.

    Reading stops one byte past the limit, so an oversized upload is never pulled in whole.
    A refused upload leaves nothing in `director`.
    """
    director.mkdir(parents=True, exist_ok=True)
    amprenta = hashlib.sha256()
    octeti = 0

    with tempfile.NamedTemporaryFile(dir=director, prefix=".incarcare-", delete=False) as temporar:
        cale_temporara = Path(temporar.name)
        try:
            while bucata := flux.read(min(_BUCATA, LIMITA_OCTETI - octeti + 1)):
                if octeti == 0 and not bucata.startswith(_SEMNATURA):
                    raise NuEstePdf
                octeti += len(bucata)
                if octeti > LIMITA_OCTETI:
                    raise DocumentPreaMare
                amprenta.update(bucata)
                temporar.write(bucata)
            if octeti == 0:
                raise NuEstePdf
        except BaseException:
            temporar.close()
            cale_temporara.unlink(missing_ok=True)
            raise

    cale = director / f"{amprenta.hexdigest()}.pdf"
    cale_temporara.replace(cale)
    return DocumentStocat(amprenta.digest(), cale, octeti)
