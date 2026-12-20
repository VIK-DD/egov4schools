# deploy/ — serverul web

`nginx.conf` e configurația serviciului `web` din [`docker-compose.yml`](../docker-compose.yml).
Imaginea se construiește din [`Dockerfile`](../Dockerfile)-ul din rădăcină: build-ul Vite cu
`VITE_ADMIN=1`, servit de nginx.

← [Înapoi la README](../README.md) · [Prezentarea](../docs/prezentare.md)

| Adresă | De unde vine |
|---|---|
| `/` și restul | site-ul static din `dist/`; orice adresă necunoscută ajunge la `index.html` |
| `/admin` | panoul, din același build |
| `/data/` | versiunea publicată live (`/srv/publicat/curent/`); dacă nu s-a publicat nimic, setul demo din build |
| `/api/` | trimis la serviciul `api` (FastAPI, portul 8000) |

## De știut

- `client_max_body_size 22m`: API-ul refuză singur peste 20 MB + 1 MB de formular, cu mesajul lui;
  nginx oprește doar ce e mult peste.
- `/data/` vine cu `Cache-Control: no-cache`, ca o publicare nouă să se vadă imediat.
- Baza de date și site-ul ascultă doar pe `127.0.0.1`. Pentru acces din afară pui în față un proxy cu HTTPS
  și setezi `ORIGINE_WEB` și `COOKIE_SECURE=true` în `.env`.
