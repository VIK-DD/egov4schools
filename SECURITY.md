# Securitate

← [Înapoi la README](README.md)

## Cum raportezi o problemă

**Nu deschide un issue public.** Un issue public arată problema tuturor înainte să fie reparată.

Raportează-o privat, din tabul **Security** al repo-ului → **Report a vulnerability**
(raportarea privată de pe GitHub). Dacă butonul nu apare, scrie-i coordonatorului,
[@VIK-DD](https://github.com/VIK-DD), pe [breabin.victor@usm.md](mailto:breabin.victor@usm.md);
nu pune detaliile într-un mesaj public.

Spune, pe cât poți:

- ce ai găsit și unde (site, panou, API, Docker);
- pașii prin care se reproduce;
- ce poate face cineva cu ea.

Raportul e citit cât de repede se poate. După reparare, dacă vrei, poți fi menționat în `CHANGELOG.md`.

## Ce intră aici

- Panoul de administrare și API-ul: autentificare, sesiuni, roluri, încărcarea fișierelor.
- Orice drum prin care datele publicate ar putea fi schimbate fără revizuire și jurnal.
- Configurația din `docker-compose.yml`, `Dockerfile` și `deploy/nginx.conf`.

## Ce nu intră aici

- O cifră greșită sau o potrivire greșită de liceu: e o problemă de date, deschide un issue obișnuit.
- Probleme din MUD: se raportează la [egov-moldova/design-system](https://github.com/egov-moldova/design-system).

## Ce face proiectul deja

- Parole cu argon2id, blocare după cinci încercări eșuate, același mesaj la orice eșec.
- Sesiuni de 8 ore; în bază stă doar amprenta tokenului.
- Cererile care schimbă ceva trebuie să vină de la originea permisă; corpul cererii e limitat înainte de a fi citit.
- Rapoartele încărcate stau în afara a ce servește web-ul; extragerea rulează într-un proces cu limite.
- Jurnal de audit în care doar se adaugă.
- Dependabot și `npm audit` / `pip-audit` la fiecare pull request.

Detaliile sunt în [`docs/backend.md`](docs/backend.md#conturi) și [`docs/api.md`](docs/api.md#erori-și-protecții).

## Versiuni

Se repară doar ramura `main`.
