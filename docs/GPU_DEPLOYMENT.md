# GPU Deployment - backend on a Windows PC

The Windows PC with an NVIDIA GPU is the production host for the backend; the Mac stays the
development machine. The reason is just one: YOLO inference on CPU occupies all 8 cores of
the Mac (~800% CPU, fans always on) and leaves the video stuttering. Moving the backend to
the GPU brings YOLO to a few milliseconds per frame and frees the CPU.

The Mac keeps serving the frontend in development (Vite, port 5173); the PC serves everything
(built frontend, API, WebSocket) from port 8000. One backend at a time: the database writer
holds an advisory lock, see `docs/DATABASE_POSTGRES.md`.

## Hardware

- NVIDIA GPU, 6 GB of VRAM recommended (check with `nvidia-smi`)
- RAM 8 GB minimum, 16 GB recommended
- 10 GB free for Python and dependencies
- Same network as the Mac, or Tailscale

## SSH on Windows

OpenSSH Server is inside Windows 10/11:

```powershell
Add-WindowsCapability -Online -Name OpenSSH.Server~~~~0.0.1.0
Start-Service sshd
Set-Service -Name sshd -StartupType 'Automatic'
```

### Passwordless key

The trap is the file path. If the Windows user is in the Administrators group, the key goes
in `C:\ProgramData\ssh\administrators_authorized_keys`, not in
`C:\Users\<utente>\.ssh\authorized_keys`; with the wrong file the connection asks for
the password and you cannot tell why.

```powershell
# Sul PC, PowerShell da amministratore
Get-Content C:\Users\<utente>\mac_key.txt | Out-File -FilePath C:\ProgramData\ssh\administrators_authorized_keys -Append -Encoding utf8

# Permessi: solo Administrators e SYSTEM, altrimenti sshd ignora il file
icacls C:\ProgramData\ssh\administrators_authorized_keys /inheritance:r
icacls C:\ProgramData\ssh\administrators_authorized_keys /grant "BUILTIN\Administrators:F"
icacls C:\ProgramData\ssh\administrators_authorized_keys /grant "NT AUTHORITY\SYSTEM":F

Restart-Service sshd
```

For a non-administrator user `ssh-copy-id` is enough, plus the permissions on the file
`$env:USERPROFILE\.ssh\authorized_keys`.

With the key working, disable the password in
`C:\ProgramData\ssh\sshd_config` (`PasswordAuthentication no`) and restart `sshd`: only
keys remain and brute force attacks disappear. Keep a backup of the private keys on the Mac
and on mobile devices.

## Network

### Tailscale Serve (recommended)

Serve exposes the backend over HTTPS with certificates managed by Tailscale and works from
any network. Two rules are needed, one for the frontend on 443 and one for the WebSocket on
8000:

```powershell
tailscale serve --https=443 --bg http://localhost:8000
tailscale serve --https=8000 --bg http://localhost:8000
tailscale serve status
```

- The syntax wants `=`: `--https=443` is correct, `--https 443` is not.
- No `tailscale cert` needed: that command writes `.crt`/`.key` files in the current
  directory that `tailscale serve` does not use; the Let's Encrypt certificates are managed
  by it, with automatic renewal.
- The configuration survives a reboot, but not a reinstall or a device replacement: after
  that, `tailscale serve reset` and reconfigure.
- Port 8000 is still needed for the WebSocket: `wss://<host>:8000/ws`.

On the Mac the rules are different, because Vite and the backend are two processes:

```bash
tailscale serve --bg http://localhost:5173          # dashboard
tailscale serve --bg --https=8000 http://localhost:8000  # API, opzionale
```

Vite accepts only allowlisted hosts: `web/vite.config.js` includes `.ts.net` as a wildcard.

### Direct LAN

Without Tailscale, open the port in the Windows firewall:

```powershell
New-NetFirewallRule -DisplayName "z21-Terminal Backend" -Direction Inbound -Protocol TCP -LocalPort 8000 -Action Allow
```

The URL is `http://192.168.1.3:8000`, explicit port mandatory, HTTP unencrypted, and it
works only at home. Useful for a quick test or when Tailscale gives trouble.

## Python and CUDA

1. Python 3.11, with "Add Python to PATH".
2. CUDA Toolkit (11.8 or 12.1 depending on the GPU), default options.
3. cuDNN, optional but recommended.
4. Check: `nvidia-smi` and `nvcc --version` must answer.

## Clone and dependencies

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

Check the GPU:

```python
import torch
print(torch.cuda.is_available())      # True
print(torch.cuda.get_device_name(0))
```

## Per-machine files

The configuration (gates, consists, locomotives, functions, thresholds) is a document in the
Postgres database on the pi4: it is not copied, every host pointing to the same
`DATABASE_URL` sees it. The seed is `config.seed.json`, and deploys with `git reset --hard`
do not touch it.

The only per-machine file is `config.local.json`, gitignored: RTSP camera credentials
and `debug.enabled`. It must be created on the PC the first time (or copied from the Mac),
and it never enters the database. The `camera` section of the saved document holds host and
stream name, the credentials stay here.

The JMRI roster is not needed by the PC: locomotives and consists come from the saved
configuration. The JMRI XMLs remain only a bootstrap fallback when the configuration has no
consists, so the PC normally does not need them.

## RTSP camera

```powershell
Test-NetConnection -ComputerName <camera-ip> -Port 554
```

If it fails: PC firewall, or camera and PC on different VLANs. To isolate the problem,
try the stream in VLC (`rtsp://<user>:<pass>@<camera-ip>:554/stream2`).

## Starting the backend

The PowerShell profile (`scripts/pc/z21-profile.ps1`, see below) is the normal route. For a
manual start:

```powershell
cd backend
..\venv\Scripts\python.exe -m uvicorn main:app --host 0.0.0.0 --port 8000
```

`--host 0.0.0.0` exposes on all interfaces; with `127.0.0.1` it answers only locally, and that
is the most frequent cause of "connection refused" from the Mac.

Check:

```powershell
Invoke-WebRequest -Uri http://localhost:8000/api/status
```

## Frontend

In production the PC builds the frontend and serves it itself. `backend/main.py` decides on
its own: if `web/dist/` exists it mounts the static files and serves everything from 8000
(production), otherwise it leaves the frontend to Vite (development). No variable to change,
and `dist/` is never on git.

In development the Mac remains with `npm run dev`; if it must talk to the PC backend, the
proxy in `web/vite.config.js` points to the PC's IP or to the Tailscale URL.

## The PowerShell profile

The `z21-*` functions live in the repo, in `scripts/pc/z21-profile.ps1`, which is the single
source: the user profile (`Documents\PowerShell\Microsoft.PowerShell_profile.ps1`) only
dot-sources it. You edit the file in the repo and run `git pull` on the PC; never edit the
profile by hand, or on the next deploy the change disappears.

The `z21-backend` task launches `powershell.exe` (the 5.1) with `start-backend.ps1`. The script:

- re-reads `PATH` from the registry, because the Task Scheduler console may have an old one
  (it was needed by ffmpeg for the camera audio);
- syncs the dependencies with `pip install -r requirements.txt` (idempotent): a new import
  without an install kills the backend at startup;
- rotates `backend.log` into `backend.log.old` and launches uvicorn with `Tee-Object`.

Commands:

| Command | What it does |
|---|---|
| `z21-backend` | interactive backend with `--reload`, for debugging |
| `z21-start` | start via Task Scheduler, first start of the session |
| `z21-restart` | stop + start, when the backend is already up |
| `z21-stop` | stops the task and the python processes |
| `z21-status` | status of the task and the processes |
| `z21-log` | `backend.log` in follow |
| `z21-deploy` | deploy from `main` |
| `z21-deploy-dev` | deploy from `develop` |
| `z21-frontend` | Vite dev server |

On the Mac the aliases are `z21` (backend and frontend in two tmux panes), `z21-kill`, `z21-env`
(venv active), `z21-tracking`; details in `docs/WEB_DASHBOARD.md`.

`z21-deploy` and `z21-deploy-dev` do: branch checkout, `git reset --hard
origin/<branch>` (the configuration is in the database, `config.local.json` is gitignored and
survives), `npm install` and `npm run build`, then `z21-restart`.

## Git and branches

The Mac works on `develop`; the PC stays on `main` in production. Fast-forward merge only:

```bash
git checkout main
git merge develop --ff-only
git push origin main
git checkout develop        # non dimenticarlo
```

In development on the PC, `z21-deploy-dev` brings the PC to `develop`, which is what you need
to try a change before the release.

## What to deploy

- backend only (`.py`): `git pull` and `z21-restart`
- frontend or dependencies: `z21-deploy` / `z21-deploy-dev`, because `dist/` must be rebuilt
- documentation only: `git pull`

A backend restart throws away the open session that does not have a Δt yet. With
`--reload` active and a video viewer open the reload hangs on "Waiting for connections
to close", because the MJPEG stream never closes: you turn it off by hand.

## Performance

Inference is not the bottleneck: measured 2026-09-10 on RTX 2060 Super with
TensorRT, ~3.9 ms median / 4.3 ms p95 per frame (frame 480x640, imgsz 640). The rest is
RTSP decoding and rendering.

The gain over the Mac is on the CPU: from ~800% (8 cores occupied by inference) to about
one core, with YOLO on the GPU.

## Decisions and dead ends

- **`Start-Process` is not detached**: attempted to launch the backend from SSH, but the
  process stays bound to the session: closing SSH kills the backend. Replaced by
  Windows Task Scheduler (`Register-ScheduledTask`), which survives SSH, logout and reboot.
- **Task Scheduler with PowerShell 7 and ANSI colours does not work**: the task console
  interprets codepage 850/1252, not ANSI, and shows the raw codes. Hybrid solution:
  PowerShell 5.1 for the task (correct colours in the native codepage), PS7 for SSH (better
  syntax). `start-backend.ps1` forces codepage 850 and turns ANSI off if it runs on PS7.
- **`--reload` + `Tee-Object` break the log file**: this is why the production task does not
  use `--reload` and a backend change requires `z21-restart`.
- **`tailscale cert` is useless with `tailscale serve`**: it writes certificates that serve
  does not read. It remains only for your own web servers (nginx, Caddy).
- **The backend serves the frontend or not based on `web/dist/`**: chosen to avoid having two
  configurations between Mac and PC, and it is why `dist/` stays gitignored.
