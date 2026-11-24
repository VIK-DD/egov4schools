# data/

## raw/

Aici pui rapoartele descărcate de la ANCE, așa cum sunt publicate, fără să le redenumești:

```
data/raw/licee_sesiune2026.pdf
data/raw/bac2024_clasament_licee.pdf
data/raw/anexa1_licee_2019.pdf
```

Folderul este ignorat de git. Documentele aparțin ANCE; le descarci de la sursă, nu le
redistribuim din acest repo. Fiecare document afișat vreodată în aplicație păstrează
link către originalul de pe `ance.gov.md` sau `mec.gov.md`, plus data descărcării.

## surse.json

Lista rapoartelor publicate de ANCE pe pagina „Transparență”: sesiunea, tipul (`licee` sau
`colegii`), adresa de unde se descarcă, amprenta SHA-256 și ce extrage pipeline-ul din
fiecare (număr de rânduri, total candidați). Numele fișierelor nu spun anul — `anexa1licee.pdf`
e sesiunea 2018, `1blic.pdf` e 2016 — așa că anul se ia de aici, nu din nume.

Testele compară fiecare raport prezent în `raw/` cu lista: o amprentă diferită înseamnă că
ANCE a republicat fișierul, un număr diferit de rânduri înseamnă că extragerea s-a stricat.

Ce nu e uniform între sesiuni:

- **2020 și 2021 lipsesc** — ANCE nu a publicat rapoarte pe instituții pentru ele.
- **`populatie`**: din 2016 rapoartele numără „absolvenții anului”. Pentru 2016 există și
  varianta „total candidați” (cu restanțierii din anii anteriori), iar pentru 2015 ANCE nu
  spune care dintre ele este (`nespecificat`). Doar `absolventi` se compară între ani.
- **Până în 2019 nu există media pe anii de liceu**, deci nici diferența dintre medii.
- **Coloana „Diferența” din rapoarte nu are semn** (e valoarea absolută). Sensul se
  calculează din cele două medii, nu se citește din PDF.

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
