# Ghidul testerului eGov4Schools

eGov4Schools ajută părinții să compare liceele din Republica Moldova după rezultatele la
bacalaureat. Datele vin din rapoartele publice ale ANCE. Un panou de administrare transformă
aceste rapoarte, după verificare umană, în datele pe care le vede site-ul.

Tu testezi două lucruri: **site-ul public** (cum îl vede un părinte) și **panoul de
administrare** (cum lucrează operatorul care încarcă rapoartele). Scopul e să găsești ce nu merge,
ce e greu de înțeles și ce arată greșit.

Ghidul e pentru testerii cu acord și cont. În open beta se testează doar site-ul public, prin
[botul de Telegram](../../bot-telegram/README.md), fără acord și fără cont.

## Înainte de a începe

- Semnezi acordul de colaborare; primești de la organizator adresa mediului de test și un cont.
- Contul e al tău: nu-l împarți. Tot ce faci în panou apare în jurnal cu numele tău.
- **Nu publica nimic.** Publicarea pune datele pe site-ul public; o face doar organizatorul.
- Nu încerca să spargi sistemul (atacuri, parole ghicite în masă). O problemă de securitate găsită
  din întâmplare o spui doar organizatorului, direct, nu într-un issue public.
- Capturile din panou și datele nepublicate rămân confidențiale (acordul, punctul 7).

## Cum raportezi o problemă

Pe GitHub: **Issues → New issue → „Problemă găsită la testare”**. Formularul îți cere:

1. ce făceai (pașii, pe scurt);
2. ce te așteptai să se întâmple;
3. ce s-a întâmplat de fapt;
4. browserul și dispozitivul (ex. Chrome pe Android, Safari pe iPhone);
5. o captură de ecran, dacă ajută (fără date nepublicate din panou).

O problemă pe issue. Dacă nu ai cont GitHub, trimite aceleași informații pe e-mail organizatorului.

## Scenarii — site-ul public

Bifează fiecare scenariu după ce l-ai parcurs; notează orice ți se pare ciudat, chiar dacă „merge”.

- [ ] **S1. Caută un liceu.** De pe pagina principală, găsește un liceu din localitatea ta, după nume.
- [ ] **S2. Lista.** Filtrează după raion, profil și limba de predare; sortează după media BAC.
  Liceele fără medie (n-a promovat nimeni) trebuie să apară la final, nu să dispară.
- [ ] **S3. Fișa liceului.** Deschide un liceu. Cifrele au sens? Graficul evoluției e lizibil?
  Diferența dintre media de la examen și cea din liceu e explicată fără să sune ca o acuzație?
- [ ] **S4. Comparația.** Compară 3 licee, apoi scoate unul și adaugă altul. Linkul paginii,
  trimis altcuiva, deschide aceeași comparație?
- [ ] **S5. Situația națională.** Graficele și tabelul pe raioane se înțeleg fără explicații?
- [ ] **S6. Pe telefon.** Refă S1–S4 pe un telefon. Ceva iese din ecran, se suprapune, e prea mic?
- [ ] **S7. Tema închisă.** Comută tema (butonul ☾). Textul se citește peste tot? Butoanele se văd?
- [ ] **S8. Doar tastatura.** Fără mouse: Tab, Shift+Tab, Enter, săgeți. Ajungi peste tot? Vezi
  mereu unde e focusul?
- [ ] **S9. Date și metodologie.** Pagina explică limitele datelor (media BAC nu măsoară predarea,
  o sesiune nu e o tendință)? Fișierul CSV se descarcă și se deschide în Excel?

## Scenarii — panoul de administrare

Folosește raportul de test [`raport-test-import.pdf`](raport-test-import.pdf): 9 rânduri inventate,
câte unul pentru fiecare caz pe care trebuie să-l trateze panoul.

- [ ] **A1. Conectarea.** Intră în cont. Apoi ieși și intră din nou. (Nu încerca parola greșită
  de 5 ori: contul se blochează 15 minute.)
- [ ] **A2. Importul.** La „Import date”, încarcă raportul de test, cu o sesiune care nu există
  încă (ex. 2030) și orice adresă `https://`. Urmărește extragerea până la coada de revizuire.
  Încarcă același fișier a doua oară: trebuie refuzat ca duplicat.
- [ ] **A3. Coada de revizuire.** Pentru fiecare rând: confirmă o potrivire, creează o instituție
  nouă sau exclude rândul (TOTAL). Rândul cu probleme blocante cere o corecție: fă-o, cu motiv.
  Încearcă scurtăturile (↑ ↓, 1–9, Enter, N, S).
- [ ] **A4. Pregătit.** Când coada e goală, „Marchează pregătit”. **Nu apăsa „Publică”.**
- [ ] **A5. Instituții.** Caută o instituție, completează-i profilurile și limbile, salvează.
  Modificarea rămâne după reîncărcarea paginii?
- [ ] **A6. Anularea.** Anulează importul tău de test, cu motivul „test”. Instituțiile create doar
  de el trebuie să dispară din „Instituții”.
- [ ] **A7. Panoul și jurnalul.** Cifrele de pe prima pagină se potrivesc cu ce ai făcut?
  Acțiunile tale apar în jurnal, cu numele tău?
- [ ] **A8. Erorile.** Încarcă un fișier care nu e PDF, un PDF gol sau o dată de descărcare din
  viitor. Mesajele de eroare spun clar ce e greșit?

## Ce contează mai mult

1. **Date greșite sau înșelătoare** (o cifră care nu corespunde raportului ANCE, un liceu potrivit
   greșit) — cel mai grav: părinții iau decizii pe baza lor.
2. Ceva care nu merge deloc (o pagină goală, un buton fără efect, o eroare).
3. Ceva greu de înțeles sau de citit (texte, contrast, telefon).
4. Detalii vizuale.
