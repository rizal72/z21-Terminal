# GPU Deployment - backend su PC Windows

Il PC Windows con GPU NVIDIA è l'host di produzione del backend; il Mac resta la macchina
di sviluppo. Il motivo è uno solo: YOLO in inferenza su CPU occupa tutti gli 8 core del Mac
(~800% CPU, ventole sempre accese) e lascia il video a scatti. Spostare il backend sulla GPU
porta YOLO a pochi millisecondi per frame e libera la CPU.

Il Mac continua a servire il frontend in sviluppo (Vite, porta 5173); il PC serve tutto
(frontend buildato, API, WebSocket) dalla porta 8000. Un solo backend per volta: il writer
del database tiene un advisory lock, vedi `docs/DATABASE_POSTGRES.md`.

## Hardware

- GPU NVIDIA, 6 GB di VRAM consigliati (verifica con `nvidia-smi`)
- RAM 8 GB minimo, 16 GB consigliati
- 10 GB liberi per Python e dipendenze
- Stessa rete del Mac, oppure Tailscale

## SSH su Windows

OpenSSH Server è dentro Windows 10/11:

```powershell
Add-WindowsCapability -Online -Name OpenSSH.Server~~~~0.0.1.0
Start-Service sshd
Set-Service -Name sshd -StartupType 'Automatic'
```

### Chiave senza password

La trappola è il percorso del file. Se l'utente Windows sta nel gruppo Administrators, la
chiave va in `C:\ProgramData\ssh\administrators_authorized_keys`, non in
`C:\Users\<utente>\.ssh\authorized_keys`; con il file sbagliato la connessione chiede la
password e non si capisce perché.

```powershell
# Sul PC, PowerShell da amministratore
Get-Content C:\Users\<utente>\mac_key.txt | Out-File -FilePath C:\ProgramData\ssh\administrators_authorized_keys -Append -Encoding utf8

# Permessi: solo Administrators e SYSTEM, altrimenti sshd ignora il file
icacls C:\ProgramData\ssh\administrators_authorized_keys /inheritance:r
icacls C:\ProgramData\ssh\administrators_authorized_keys /grant "BUILTIN\Administrators:F"
icacls C:\ProgramData\ssh\administrators_authorized_keys /grant "NT AUTHORITY\SYSTEM":F

Restart-Service sshd
```

Per un utente non amministratore basta `ssh-copy-id` e i permessi sul file
`$env:USERPROFILE\.ssh\authorized_keys`.

Con la chiave che funziona, disabilita la password in
`C:\ProgramData\ssh\sshd_config` (`PasswordAuthentication no`) e riavvia `sshd`: restano
solo le chiavi e spariscono gli attacchi brute force. Tieni un backup delle chiavi private
sul Mac e sui dispositivi mobili.

## Rete

### Tailscale Serve (raccomandato)

Serve espone il backend in HTTPS con certificati gestiti da Tailscale e funziona da
qualunque rete. Servono due regole, una per il frontend sulla 443 e una per il WebSocket
sulla 8000:

```powershell
tailscale serve --https=443 --bg http://localhost:8000
tailscale serve --https=8000 --bg http://localhost:8000
tailscale serve status
```

- La sintassi vuole `=`: `--https=443` è corretto, `--https 443` no.
- Non serve `tailscale cert`: quel comando scrive file `.crt`/`.key` nella directory
  corrente che `tailscale serve` non usa; i certificati Let's Encrypt li gestisce lui, con
  rinnovo automatico.
- La configurazione sopravvive al reboot, ma non alla reinstallazione o alla sostituzione
  del dispositivo: dopo, `tailscale serve reset` e riconfigura.
- La porta 8000 resta necessaria per il WebSocket: `wss://<host>:8000/ws`.

Sul Mac le regole sono diverse, perché Vite e backend sono due processi:

```bash
tailscale serve --bg http://localhost:5173          # dashboard
tailscale serve --bg --https=8000 http://localhost:8000  # API, opzionale
```

Vite accetta solo host in allowlist: `web/vite.config.js` include `.ts.net` come wildcard.

### LAN diretta

Senza Tailscale, apri la porta nel firewall di Windows:

```powershell
New-NetFirewallRule -DisplayName "z21-Terminal Backend" -Direction Inbound -Protocol TCP -LocalPort 8000 -Action Allow
```

L'URL è `http://192.168.1.3:8000`, porta esplicita obbligatoria, HTTP non cifrato, e
funziona solo a casa. Utile per un test rapido o quando Tailscale dà problemi.

## Python e CUDA

1. Python 3.11, con "Add Python to PATH".
2. CUDA Toolkit (11.8 o 12.1 secondo la GPU), opzioni di default.
3. cuDNN, opzionale ma consigliato.
4. Verifica: `nvidia-smi` e `nvcc --version` devono rispondere.

## Clone e dipendenze

```powershell
git clone https://github.com/rizal72/z21-Terminal.git
cd z21-Terminal
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install -r backend\requirements.txt
pip install -r scripts\requirements.txt
pip install -r requirements-gpu.txt
```

Verifica GPU:

```python
import torch
print(torch.cuda.is_available())      # True
print(torch.cuda.get_device_name(0))
```

## File per macchina

La configurazione (gate, consist, locomotive, funzioni, soglie) è un documento nel
database Postgres sul pi4: non si copia, la vede ogni host che punta allo stesso
`DATABASE_URL`. Il seed è `config.seed.json`, e i deploy con `git reset --hard` non lo
toccano.

L'unico file per macchina è `config.local.json`, gitignored: credenziali della camera RTSP
e `debug.enabled`. Va creato sul PC la prima volta (o copiato dal Mac), e non entra mai nel
database. La sezione `camera` del documento salvato tiene host e nome stream, le credenziali
stanno qui.

Il roster JMRI non serve al PC: locomotive e consist arrivano dalla configurazione salvata.
Gli XML JMRI restano solo un fallback di bootstrap quando la configurazione non ha consist,
quindi il PC normalmente non ne ha bisogno.

## Camera RTSP

```powershell
Test-NetConnection -ComputerName <camera-ip> -Port 554
```

Se fallisce: firewall del PC, oppure camera e PC su VLAN diverse. Per isolare il problema,
prova lo stream in VLC (`rtsp://<user>:<pass>@<camera-ip>:554/stream2`).

## Avvio del backend

Il profilo PowerShell (`scripts/pc/z21-profile.ps1`, vedi sotto) è la via normale. Per un
avvio a mano:

```powershell
cd backend
..\venv\Scripts\python.exe -m uvicorn main:app --host 0.0.0.0 --port 8000
```

`--host 0.0.0.0` espone su tutte le interfacce; con `127.0.0.1` risponde solo in locale, ed è
la causa più frequente di "connection refused" dal Mac.

Verifica:

```powershell
Invoke-WebRequest -Uri http://localhost:8000/api/status
```

## Frontend

In produzione il PC builda il frontend e lo serve lui. `backend/main.py` decide da solo:
se `web/dist/` esiste monta gli statici e serve tutto dalla 8000 (production), altrimenti
lascia il frontend a Vite (development). Nessuna variabile da cambiare, e `dist/` non è mai
su git.

In sviluppo resta il Mac con `npm run dev`; se deve parlare con il backend del PC, il proxy
in `web/vite.config.js` punta all'IP del PC o all'URL Tailscale.

## Il profilo PowerShell

Le funzioni `z21-*` vivono nel repo, in `scripts/pc/z21-profile.ps1`, che è la fonte unica:
il profilo dell'utente (`Documents\PowerShell\Microsoft.PowerShell_profile.ps1`) lo
dot-sourca soltanto. Si modifica il file nel repo e si fa `git pull` sul PC; mai modificare
il profilo a mano, o al deploy successivo la modifica sparisce.

Il task `z21-backend` lancia `powershell.exe` (la 5.1) con `start-backend.ps1`. Lo script:

- rilegge `PATH` dal registro, perché la console del Task Scheduler può averne uno vecchio
  (serviva a ffmpeg per l'audio della camera);
- sincronizza le dipendenze con `pip install -r requirements.txt` (idempotente): un import
  nuovo senza install fa morire il backend all'avvio;
- ruota `backend.log` in `backend.log.old` e lancia uvicorn con `Tee-Object`.

Comandi:

| Comando | Cosa fa |
|---|---|
| `z21-backend` | backend interattivo con `--reload`, per debug |
| `z21-start` | avvio via Task Scheduler, primo avvio della sessione |
| `z21-restart` | stop + start, quando il backend è già su |
| `z21-stop` | ferma il task e i processi python |
| `z21-status` | stato del task e dei processi |
| `z21-log` | `backend.log` in follow |
| `z21-deploy` | deploy da `main` |
| `z21-deploy-dev` | deploy da `develop` |
| `z21-frontend` | Vite dev server |

Sul Mac gli alias sono `z21` (backend e frontend in due pane tmux), `z21-kill`, `z21-env`
(venv attivo), `z21-tracking`; dettagli in `docs/WEB_DASHBOARD.md`.

`z21-deploy` e `z21-deploy-dev` fanno: checkout del branch, `git reset --hard
origin/<branch>` (la configurazione è nel database, `config.local.json` è gitignored e
sopravvive), `npm install` e `npm run build`, poi `z21-restart`.

## Git e branch

Il Mac lavora su `develop`; il PC sta su `main` in produzione. Merge solo fast-forward:

```bash
git checkout main
git merge develop --ff-only
git push origin main
git checkout develop        # non dimenticarlo
```

In sviluppo sul PC, `z21-deploy-dev` porta il PC su `develop`, che è quello che serve per
provare una modifica prima della release.

## Cosa deployare

- solo backend (`.py`): `git pull` e `z21-restart`
- frontend o dipendenze: `z21-deploy` / `z21-deploy-dev`, perché `dist/` va ricostruito
- solo documentazione: `git pull`

Un riavvio del backend butta via la sessione aperta che non ha ancora un Δt. Con
`--reload` attivo e un video viewer aperto il reload si blocca su "Waiting for connections
to close", perché lo stream MJPEG non chiude mai: si spegne a mano.

## Prestazioni

L'inferenza non è il collo di bottiglia: misurata 2026-09-10 su RTX 2060 Super con
TensorRT, ~3.9 ms mediana / 4.3 ms p95 per frame (frame 480x640, imgsz 640). Il resto è
decodifica RTSP e rendering.

Il guadagno rispetto al Mac è sulla CPU: da ~800% (8 core occupati dall'inferenza) a circa
un core, con YOLO sulla GPU.

## Decisions and dead ends

- **`Start-Process` non è detached**: tentato per lanciare il backend da SSH, ma il
  processo resta legato alla sessione: chiudendo SSH il backend muore. Sostituito da
  Windows Task Scheduler (`Register-ScheduledTask`), che sopravvive a SSH, logout e reboot.
- **Task Scheduler con PowerShell 7 e colori ANSI non funziona**: la console del task
  interpreta la codepage 850/1252, non ANSI, e mostra i codici grezzi. Soluzione ibrida:
  PowerShell 5.1 per il task (colori corretti in codepage nativa), PS7 per SSH (sintassi
  migliore). `start-backend.ps1` forza la codepage 850 e spegne ANSI se gira su PS7.
- **`--reload` + `Tee-Object` rompono il file di log**: per questo il task di produzione non
  usa `--reload` e un cambio di backend richiede `z21-restart`.
- **`tailscale cert` è inutile con `tailscale serve`**: scrive certificati che serve non
  legge. Rimane solo per server web propri (nginx, Caddy).
- **Il backend serve il frontend o no in base a `web/dist/`**: scelta per non avere due
  configurazioni tra Mac e PC, ed è il motivo per cui `dist/` resta gitignored.
