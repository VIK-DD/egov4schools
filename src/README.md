# src/ — interfața

Site-ul public și panoul de administrare, într-o singură aplicație React 19 + TypeScript,
construită cu Vite. Componentele vizuale sunt elementele `<mud-*>` din [MUD](../docs/mud.md).

← [Înapoi la README](../README.md)

## Cum e legată

```mermaid
flowchart LR
    H["index.html<br/>încarcă MUD"] --> M["main.tsx"] --> A["App.tsx<br/>alege ecranul"]
    A --> P["pages/<br/>ecranele publice"]
    A -. "doar în dev sau VITE_ADMIN=1" .-> AD["pages/admin/<br/>panoul"]
    P --> D["lib/date.tsx<br/>/data/licee.json"]
    AD --> API["lib/admin/api.ts<br/>/api/…"]
```

Site-ul public citește un singur fișier static, `/data/licee.json`. Panoul vorbește doar cu API-ul.
Ecranele de admin se descarcă abia la prima vizită pe `/admin`, deci un vizitator obișnuit nu le primește.

## Fișierele

| Fișier | Ce face |
|---|---|
| `main.tsx` | pornește aplicația React |
| `App.tsx` | alege ecranul după adresă; cadrul public sau cadrul panoului |
| `mud.d.ts` | tipurile TypeScript pentru elementele `<mud-*>` |
| `styles/app.css` | toată stilizarea, doar cu tokens MUD, nicio valoare scrisă de mână |

### `pages/` — ecranele publice

| Fișier | Adresă | Ce arată |
|---|---|---|
| `Acasa.tsx` | `/` | cele mai bune rezultate din ultima sesiune, raioanele, cifrele naționale |
| `LiceeList.tsx` | `/licee` | lista, cu căutare, filtre, sortare și paginare păstrate în adresă |
| `Comparatie.tsx` | `/comparatie` | până la 3 licee alăturate |
| `FisaLiceu.tsx` | `/liceu/<id>` | fișa unui liceu: evoluție, discipline, diferența dintre medii |
| `Situatia.tsx` | `/national` | situația națională |
| `Metodologie.tsx` | `/metodologie` | sursele, prelucrarea, limitările |
| `Negasit.tsx` | orice altceva | pagina 404 |

### `pages/admin/` — panoul

| Fișier | Adresă | Ce face |
|---|---|---|
| `Panou.tsx` | `/admin` | sumarul: registru, sesiuni, coada de revizuire, ultimul import |
| `Import.tsx` | `/admin/import` | încărcarea unui raport și urmărirea extragerii |
| `Revizuire.tsx` | `/admin/revizuire` | coada: decizii, excluderi, corecții, „pregătit”, publicare |
| `Institutii.tsx` | `/admin/institutii` | registrul de instituții și aliasurile lor |
| `Documente.tsx` | `/admin/documente` | rapoartele încărcate |
| `Publicari.tsx` | `/admin/publicari` | versiunile publicate și retragerea celei live |
| `Jurnal.tsx` | `/admin/jurnal` | jurnalul de activitate |
| `Conturi.tsx` | `/admin/conturi` | conturile (doar pentru administrator) |

### `components/`

| Fișier | Ce face |
|---|---|
| `Antet.tsx`, `Subsol.tsx` | antetul și subsolul site-ului public |
| `Pagina.tsx` | așteaptă setul de date; arată încărcarea sau eroarea |
| `BandaDemo.tsx` | banda galbenă când datele sunt demonstrative |
| `Grafice.tsx` | graficele cu bare, fără bibliotecă externă |
| `ButonCompara.tsx`, `TavaComparatie.tsx` | adăugarea în comparație și tava de jos |
| `LimitaEroare.tsx` | prinde o eroare dintr-un ecran fără să cadă tot site-ul |
| `admin/Cadru.tsx` | meniul lateral al panoului |
| `admin/Poarta.tsx` | conectarea: nimic din panou nu apare până nu știe API-ul cine ești |

### `lib/`

| Fișier | Ce face |
|---|---|
| `types.ts` | forma setului de date (`Dataset`, `Liceu`, `Sesiune`) |
| `date.tsx` | încarcă și verifică `licee.json` |
| `router.tsx` | router-ul propriu, fără dependențe; `/admin` dă 404 în build-ul public |
| `statistici.ts` | mediile, ponderile și pozițiile calculate în browser |
| `comparatie.ts` | selecția pentru comparație, salvată în browser și aceeași în toate tab-urile |
| `format.ts` | numere și procente în formatul românesc |
| `useTema.ts` | tema deschisă sau închisă, salvată în browser |
| `admin/api.ts` | singurul drum al panoului spre backend |
| `admin/text.ts` | etichetele românești pentru codurile din API |

## Reguli

- Fiecare culoare, spațiere, rază și mărime de font vine dintr-un token MUD.
- Pe fundaluri colorate, textul ia `--color-text-base-inverse-on-color`; pe `-secondary`, perechea `-on-secondary`.
- Orice ecran nou se verifică în ambele teme înainte de commit.
