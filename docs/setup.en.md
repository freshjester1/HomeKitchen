# Install and maintain HomeKitchen

[Home](../README.en.md) · [Руководство на русском](setup.md)

## 1. Requirements

Install Git and start [Docker Engine with Compose v2](https://docs.docker.com/engine/install/) or Docker Desktop with Linux containers. Run `git --version` and `docker compose version` to check the prerequisites. Create a Telegram bot via [@BotFather](https://t.me/BotFather), collect members’ numeric Telegram IDs, and provide an HTTPS origin for the Mini App. You can use the bundled Caddy profile or an existing HTTPS reverse proxy. The bot uses Telegram long polling.

The application, SQLite and optional HTTPS reverse proxy run through Compose. Each household provides its own local `.env`, which Compose passes to the container at startup. Household data and recipe photos live in a named volume.

| Host | How to run |
| --- | --- |
| Ubuntu and supported Linux distributions | Docker Engine and Compose v2. Choose `amd64` or `arm64` for the CPU. |
| Windows | Docker Desktop with Linux containers, such as the WSL 2 backend. Use `amd64` for x64 or `arm64` on supported Windows on Arm. |
| macOS | Docker Desktop for Intel (`amd64`) or Apple Silicon (`arm64`). |

These platforms run the Linux container. Telegram Mini App still needs an HTTPS origin reachable by household devices.

## 2. Clone and configure

```bash
git clone https://github.com/freshjester1/HomeKitchen.git
cd HomeKitchen
git checkout v0.0.16
cp .env.example .env
chmod 600 .env
```

On PowerShell, use `Copy-Item .env.example .env`, skip `chmod`, and use `curl.exe` for the checks below. Edit `.env` locally. Example with dummy Telegram IDs:

```dotenv
TELEGRAM_BOT_TOKEN=
MINI_APP_URL=https://kitchen.example.org
KITCHEN_OWNER_ID=10001
KITCHEN_MEMBERS='{"10001":"Member 1","10002":"Member 2"}'
KITCHEN_PEOPLE=3
TZ=Europe/Moscow
```

| Variable | Value |
| --- | --- |
| `TELEGRAM_BOT_TOKEN` | Token issued by @BotFather for your bot |
| `MINI_APP_URL` | External HTTPS origin. Include a non-default port if needed. No path or query string |
| `KITCHEN_OWNER_ID` | Numeric Telegram ID from `KITCHEN_MEMBERS` |
| `KITCHEN_MEMBERS` | Single-quoted JSON object mapping up to 12 numeric IDs to unique display names |
| `KITCHEN_PEOPLE` | Initial number eating, from the account count through 12 |
| `TZ` | Local time zone for dates and reminders |
| `PUBLIC_DOMAIN` | Hostname used by the optional Compose `tls` profile |

Send `/start` to the new bot in a private chat. Before starting the application, run the command below. It calls [`getUpdates`](https://core.telegram.org/bots/api#getupdates) and prints numeric sender IDs. Enter the token at the `Bot token` prompt, which hides it while you type.

```bash
docker run --rm -it python:3.13-slim python -c "from getpass import getpass; from json import load; from urllib.request import urlopen; token=getpass('Bot token: '); data=load(urlopen('https://api.telegram.org/bot'+token+'/getUpdates',timeout=15)); print(*sorted({m['from']['id'] for update in data['result'] if (m:=update.get('message')) and m['chat']['type']=='private'}),sep=chr(10))"
```

For multiple members, have them send `/start` one at a time and check the IDs in order. If the command prints nothing, send `/start` again. Run one bot instance per token.

`KITCHEN_CURRENCY`, `KITCHEN_DEFAULT_BUDGET` and `KITCHEN_MAX_BUDGET` are optional. `KITCHEN_REFERENCE_PRICES=auto` enables ruble estimates. For other currencies, enter local package prices. AI is optional. Configure `GROQ_API_KEY`, `OPENROUTER_API_KEY`, or `CLOUDFLARE_API_TOKEN` together with `CLOUDFLARE_ACCOUNT_ID`. Groq and OpenRouter accept a secondary `_2` key. Check your provider’s pricing and quotas.

## 3. Start with Docker Compose

With an existing HTTPS reverse proxy on the same host, forward traffic to `http://127.0.0.1:8765`. If you change `COOKINGPUP_HTTP_PORT` in `.env`, use that port in the proxy configuration and local health check.

```bash
docker compose config --quiet
docker compose up -d --build --wait --wait-timeout 90
docker compose ps
curl -fsS http://127.0.0.1:8765/health
```

To use bundled [Caddy](https://caddyserver.com/docs/automatic-https), point an A record at the host's public IPv4 address. Add an AAAA record only if the host is reachable over IPv6. Set `PUBLIC_DOMAIN` and the matching HTTPS address in `MINI_APP_URL`. TCP ports 80 and 443 must be free and reachable from the internet. Behind a router, forward them to the host running Docker.

```bash
docker compose --profile tls config --quiet
docker compose --profile tls up -d --build --wait --wait-timeout 90
docker compose --profile tls ps
curl -fsS https://kitchen.example.org/health
```

Replace `kitchen.example.org` with your domain. If the local health check passes but the external URL fails, check DNS, port reachability, and `docker compose --profile tls logs --tail=100 https`. Test the external URL on a phone using mobile data to verify access from outside your home network.

### Optional: load the prebuilt image

The regular installation builds locally with `docker compose up -d --build`. The `.tar.gz` is a saved Docker image and `.sha256` contains its checksum. These files support updates without rebuilding, including Telegram updates on a configured VPS.

Download the image archive and its `.sha256` file from the [release](https://github.com/freshjester1/HomeKitchen/releases/tag/v0.0.16) into the same directory:

```bash
sha256sum -c cookingpup-0.0.16-linux-amd64.tar.gz.sha256
docker load -i cookingpup-0.0.16-linux-amd64.tar.gz
```

Set `COOKINGPUP_IMAGE=cookingpup:0.0.16` in `.env`, then run `docker compose up -d --no-build --pull never --wait --wait-timeout 90` from the project directory. For bundled Caddy, pull it with `docker compose --profile tls pull https` first and add `--profile tls` to the `up` command. For ARM64, choose the `arm64` archive and checksum. On Windows, use `Get-FileHash -Algorithm SHA256 <archive>` and compare the hash with the first line of the checksum file. On macOS, use `shasum -a 256 -c <file.sha256>`.

## 4. First launch and verification

1. Check for `healthy` in `docker compose ps` and `{"ok":true}` from `/health`.
2. Send `/start`, open the Mini App, and configure portions, preferences, cooking days and equipment under **More → Profiles**.
3. Generate a menu, check the shopping list and open the cooking plan. Check shared access with a second allowed account.
4. If you connected an AI provider, request new ideas. The owner can view provider statistics in **More → Settings → AI settings**.

Use `docker compose logs --tail=100 app` for startup errors. After editing `.env`, recreate the app with `docker compose up -d --force-recreate app`. Add `--no-build --pull never` for a prebuilt image.

### Telegram commands

`/start` opens the kitchen. The Mini App contains the menu, shopping list, cooking plan, and AI ideas. On a VPS configured for Telegram updates, the owner can use `/update`.

## 5. Backup and update

SQLite is `/data/kitchen.sqlite3` in the `kitchen-data` volume. Use an online backup before upgrading:

```bash
docker compose exec -T app python -c "import os, sqlite3; s=sqlite3.connect('/data/kitchen.sqlite3'); d=sqlite3.connect('/tmp/backup.sqlite3'); s.backup(d); assert d.execute('PRAGMA quick_check').fetchone()==('ok',); d.close(); s.close(); os.chmod('/tmp/backup.sqlite3',0o600)"
```

Save the backup from the container to your computer. On Linux, macOS, or WSL:

```bash
(umask 077; docker compose exec -T app cat /tmp/backup.sqlite3 > ../homekitchen-backup.sqlite3)
```

On Windows PowerShell, use Base64 to transfer the binary file without text conversion:

```powershell
$encoded = docker compose exec -T app python -c "import base64; from pathlib import Path; print(base64.b64encode(Path('/tmp/backup.sqlite3').read_bytes()).decode('ascii'))"
if ($LASTEXITCODE -ne 0) { throw 'Could not read the backup' }
[IO.File]::WriteAllBytes((Join-Path $PWD.Path '../homekitchen-backup.sqlite3'), [Convert]::FromBase64String(($encoded -join '')))
```

Check that the saved file exists and is nonempty, then remove the temporary copy inside the container:

```bash
docker compose exec -T app rm /tmp/backup.sqlite3
```

Save the copy in a folder only you can access. Pick a different destination name for subsequent backups to keep earlier snapshots. SQLite contains household data and uploaded recipe photos. To restore the whole installation, also save `.env` and your HTTPS configuration outside Git, preferably on another device.

To upgrade, take a backup, run `git fetch --tags` and `git checkout <new-tag>`, then follow your chosen launch procedure. To use a prebuilt image, verify and load the new archive and update `COOKINGPUP_IMAGE`. When switching back to a source build, remove the old `COOKINGPUP_IMAGE` value from `.env`. Keep the same Compose directory or project name to reuse the existing volume. `docker compose down` preserves the volume. `docker compose down --volumes` removes household data.

The Mini App displays the version bundled in the container. A newer release is shown when a host process writes a newer version to `latest-release.txt` beside SQLite. A Linux VPS with the [host updater](host-updates.md) polls published releases every five minutes and supports owner confirmation in the bot’s private chat. A standard Compose installation supports manual updates.

## 6. Checks and releases

CI runs Python regressions, Chromium browser tests, Docker builds and a Compose smoke test with synthetic configuration. A `vX.Y.Z` tag publishes Linux amd64 and arm64 image archives with SHA-256 files. Releases increment through `v0.0.100`, followed by `v0.1.0`.

Project rights are retained by the owner. No separate license is specified.
