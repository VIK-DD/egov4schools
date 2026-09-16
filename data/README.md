# data/

## raw/

Aici pui rapoartele descărcate de la ANCE, așa cum sunt publicate, fără să le redenumești:

```
data/raw/bac2019_rezultate_finale_licee.pdf
data/raw/bac2021_rezultate_finale_licee.pdf
data/raw/bac2025_rezultate_finale_licee.pdf
```

Folderul este ignorat de git. Documentele aparțin ANCE; le descarci de la sursă, nu le
redistribuim din acest repo. Fiecare document afișat vreodată în aplicație păstrează
link către originalul de pe `ance.gov.md` sau `mec.gov.md`, plus data descărcării.

## registru.json

Registrul de instituții, cu identificatori stabili. Se construiește incremental:
prima sesiune importată îl creează, fiecare sesiune următoare adaugă doar instituțiile noi.

```json
{
  "lt-chisinau-spiru-haret": {
    "cheie": "SPIRUHARET",
    "denumire": "Liceul Teoretic „Spiru Haret”",
    "raion": "Chișinău",
    "localitate": "Chișinău",
    "aliasuri": [
      "INSTITUŢIA PUBLICĂ LICEUL TEORETIC \"SPIRU HARET\"",
      "Instituţia Publică Liceul Teoretic \"\"Spiru Haret\"\""
    ]
  }
}
```

Tabelul de alias-uri se publică odată cu datele. Asta permite oricui să verifice
potrivirile, nu doar să aibă încredere în ele.

## randuri.json

Ieșirea intermediară a lui `extract_ance.py` — un rând per instituție, exact cum a fost
citit din PDF, înainte de normalizare. Ignorat de git; se regenerează oricând.
