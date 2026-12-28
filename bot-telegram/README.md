# bot-telegram/ — testerii open beta

Botul prin care se înscriu testerii, primesc misiuni și raportează probleme. Rulează pe
[Telegram Serverless](https://core.telegram.org/bots/serverless): codul și baza de date stau la Telegram,
deci nu ai nevoie de server.

← [Înapoi la README](../README.md) · [Ghidul testerului](../docs/qa/ghid-tester.md)

## Cum merge

```mermaid
flowchart LR
    A["Instagram<br/>linkul din bio"] --> B["Bot<br/>înscriere în 2 atingeri"]
    B --> C["Misiuni scurte<br/>pe site"]
    C --> D["Raport<br/>un mesaj + captură"]
    D --> E["Echipa<br/>răspunde sau rezolvă"]
    E --> B
    E --> F["Issue pe GitHub<br/>dacă merită"]
```

- **Testerul** apasă rolul și dispozitivul, atât. Până la lansare e pe lista de așteptare și poate trimite idei.
  După lansare primește câte o misiune și spune „A mers”, „A fost greu” sau „Nu a mers”.
- **Echipa** primește fiecare raport cu număr. Un răspuns la raport ajunge la tester, fără numele celui care a scris.
  „Rezolvat” îi mulțumește testerului; „Închide” scoate raportul din listă fără mesaj; „GitHub” deschide un issue
  completat, pe care îl verifici și îl trimiți tu, pentru că e public.
- **Canalul** e doar pentru noutăți. Discuțiile și rapoartele trec prin bot, ca să nu se piardă.

Beta deschisă acoperă doar **site-ul public**. Panoul de administrare se testează separat, cu acord și cont,
după [ghidul testerului](../docs/qa/ghid-tester.md).

## Ce date păstrează

Site-ul rămâne fără conturi și fără date personale. Botul e separat și păstrează minimul: ID-ul numeric de Telegram
(fără el nu poate răspunde), rolul, dispozitivul, sursa înscrierii și ce scrie testerul. Numele și `@username` nu se salvează
și nu apar la echipă. `/sterge` șterge înscrierea și misiunile și rupe legătura cu rapoartele trimise.

## Pornirea

Ai nevoie de Node 22 și de contul tău de Telegram.

1. În Telegram, la [@BotFather](https://t.me/BotFather): `/newbot`, un nume și un `@username` care se termină în `bot`.
2. Tot acolo, deschide botul → **Serverless** → pornește-l → **CLI Access** → copiază **Access token**.
   E o parolă: nu o trimite nimănui și nu o pune în repo.
3. În terminal:

   ```bash
   cd bot-telegram
   npm run login      # lipești tokenul de la pasul 2
   npm run deploy     # urcă codul
   npm run migrate    # creează tabelele; confirmi când întreabă
   ```

4. **Imediat după**, scrie-i botului `/revendica`. Primul care o scrie devine proprietar, o singură dată.
5. Fă un canal public pentru noutăți, apoi scrie-i botului `/canal @numele_canalului`.
6. Opțional, dacă te ajută cineva: fă un grup, adaugă botul și scrie acolo `/echipa` (nu ca administrator anonim).
   Rapoartele ajung în grup. Fără grup, ajung la tine în privat.

Linkul pentru Instagram: `https://t.me/<username_bot>?start=instagram`. Ce pui după `start=` apare la `/statistici`
ca sursă, deci poți folosi `story`, `bio`, `afis`.

## Lansarea

1. Site-ul trebuie să fie public, la o adresă `https://`. Deschide-l de pe telefon.
2. `/link https://adresa-site-ului`
3. `/lanseaza` → confirmi. Toți cei înscriși primesc linkul și prima misiune. Nu se poate lua înapoi.

Data afișată înainte de lansare e `DATA_LANSARE` din [`tgcloud/lib/config.js`](tgcloud/lib/config.js), iar misiunile sunt
în același fișier. După o schimbare: `npm run deploy`.

## Comenzile proprietarului

| Comandă | Ce face |
|---|---|
| `/statistici` | testeri, surse, misiuni, rapoarte deschise (merge și în grup) |
| `/rapoarte` | retrimite cele mai vechi 10 rapoarte deschise (merge și în grup) |
| `/anunt` | ca răspuns la un mesaj al tău: îl trimite tuturor testerilor, după confirmare |
| `/link`, `/canal`, `/lanseaza`, `/echipa` | vezi mai sus |
| `/ajutor` | lista asta |

## Texte pentru canal

**Descrierea canalului**

> Noutăți despre eGov4Schools, site-ul care compară liceele din Moldova după rezultatele la BAC. Proiect independent,
> nu aparține Ministerului Educației. Vrei să testezi? Scrie-i botului: @username_bot

**Prima postare**

> Pe 31 ianuarie deschidem beta eGov4Schools.
>
> E un site pe care părinții pot compara liceele din Moldova după rezultatele la bacalaureat. Căutăm oameni care să-l
> încerce 10 minute și să ne spună sincer ce nu merge și ce nu se înțelege.
>
> Te înscrii din două atingeri: @username_bot

**În ziua lansării**

> Beta e deschisă. Cauți un liceu pe care îl știi, îl compari cu alte două și ne scrii ce a fost neclar.
>
> Începe aici: @username_bot

## Codul

| Fișier | Ce face |
|---|---|
| `tgcloud/handlers/` | intrarea pentru mesaje și pentru butoane |
| `tgcloud/lib/` | înscrierea și misiunile, rapoartele, comenzile echipei, textele fixe |
| `tgcloud/tasks/difuzeaza.js` | trimite un mesaj tuturor, în runde, respectând limitele Telegram |
| `tgcloud/schema.js` | tabelele |
| `tests/` | testele, pe o bază SQLite în memorie și un Telegram simulat |

`npm test` rulează testele; nu instalează nimic. CLI-ul Telegram se descarcă prin `npx`, la o versiune fixă,
doar când publici.
