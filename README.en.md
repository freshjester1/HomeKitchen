# CookingPup

[Русский](README.md) · **English**

CookingPup is a self-hosted Telegram bot and Mini App for household meals, groceries, pantry stock and cooking. Each deployment serves one household. Stable release **v0.0.12**.

## Interface

These screenshots show v0.0.10 using a separate demo kitchen. The bottom tabs open Today, Menu, Shopping, Stock and More. The cooking plan is available from Today and Menu. More opens recipes, profiles, statistics and app settings.

| Today | Menu | Shopping |
| --- | --- | --- |
| <img src="docs/screenshots/today.png" width="230" alt="Today view and cooking plan entry"> | <img src="docs/screenshots/menu.png" width="230" alt="Weekly menu controls and budget"> | <img src="docs/screenshots/shopping.png" width="230" alt="Groceries and cost estimate"> |

| Recipe | Cooking plan | Kitchen settings |
| --- | --- | --- |
| <img src="docs/screenshots/recipe.png" width="230" alt="Expanded recipe photo and ingredients"> | <img src="docs/screenshots/cooking.png" width="230" alt="Cooking preparation and schedule"> | <img src="docs/screenshots/kitchen-settings.png" width="230" alt="Cooking days, meal types and equipment"> |

- Plan for 1–12 people, choose breakfast, lunch and dinner, and set 1–7 cooking days. Compare three menu options, set a budget and edit individual meals.
- Share a shopping list with pack sizes, stock on hand, expiry dates and actual unit prices. Find recipes based on unreserved stock.
- Browse 100 illustrated recipes, add your own, follow parallel cooking steps and receive timers in Telegram.
- Optionally request recipe ideas from Groq, OpenRouter or Cloudflare Workers AI. Menu generation from the catalog, shopping calculations and pantry suggestions run locally.

The main UI labels can be switched to English. Recipe content and some messages are in Russian. [Architecture](docs/architecture.md) · [Security](SECURITY.md) · [Changelog](CHANGELOG.md)

## 1. Requirements

Install [Docker Engine and Compose v2](https://docs.docker.com/engine/install/) or use Docker Desktop for development. Create a Telegram bot via [@BotFather](https://t.me/BotFather), collect members’ numeric Telegram IDs, and provide an HTTPS origin for the Mini App. You can use the bundled Caddy profile or an existing HTTPS reverse proxy. The bot uses Telegram long polling.

The application, SQLite and optional HTTPS reverse proxy run through Compose. Each household provides its own local `.env`, which Compose passes to the container at startup. Household data and recipe photos live in a named volume.

| Host | How to run |
| --- | --- |
| Ubuntu and supported Linux distributions | Docker Engine and Compose v2. Choose `amd64` or `arm64` for the CPU. |
| Windows | Docker Desktop with Linux containers, such as the WSL 2 backend. Use `amd64` for x64 or `arm64` on supported Windows on Arm. |
| macOS | Docker Desktop for Intel (`amd64`) or Apple Silicon (`arm64`). |

These platforms run the Linux container. Telegram Mini App still needs an HTTPS origin reachable by household devices.

## 2. Clone and configure

```bash
git clone https://github.com/freshjester1/CookingPup-public.git
cd CookingPup-public
git checkout v0.0.12
cp .env.example .env
chmod 600 .env
```

Use `Copy-Item .env.example .env` on PowerShell. Edit `.env` locally. Example with dummy Telegram IDs:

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

Have each member send `/start` to the new bot. Before starting the container, query [`getUpdates`](https://core.telegram.org/bots/api#getupdates) locally and read `message.from.id`. Keep both the token and response private. Run one bot instance per token.

`KITCHEN_CURRENCY`, `KITCHEN_DEFAULT_BUDGET` and `KITCHEN_MAX_BUDGET` are optional. `KITCHEN_REFERENCE_PRICES=auto` enables ruble estimates. For other currencies, enter local package prices. AI is optional. Configure `GROQ_API_KEY`, `OPENROUTER_API_KEY`, or `CLOUDFLARE_API_TOKEN` together with `CLOUDFLARE_ACCOUNT_ID`. Groq and OpenRouter accept a secondary `_2` key. Check your provider’s pricing and quotas.

## 3. Start with Docker Compose

With an existing HTTPS reverse proxy, forward traffic to `http://127.0.0.1:8765` and run:

```bash
docker compose config --quiet
docker compose up -d --build
docker compose ps
curl -fsS http://127.0.0.1:8765/health
```

To use bundled [Caddy](https://caddyserver.com/docs/automatic-https), point a public DNS record at your server, configure `PUBLIC_DOMAIN` and the matching `MINI_APP_URL`, and make sure TCP ports 80 and 443 are reachable and free:

```bash
docker compose --profile tls config --quiet
docker compose --profile tls up -d --build
docker compose --profile tls ps
curl -fsS https://kitchen.example.org/health
```

### Optional: load the prebuilt image

The regular installation builds locally with `docker compose up -d --build`. The `.tar.gz` is a saved Docker image and `.sha256` contains its checksum. These files support updates without rebuilding, including Telegram updates on a configured VPS.

Download the image archive and its `.sha256` file from the [release](https://github.com/freshjester1/CookingPup-public/releases/tag/v0.0.12) into the same directory:

```bash
sha256sum -c cookingpup-0.0.12-linux-amd64.tar.gz.sha256
docker load -i cookingpup-0.0.12-linux-amd64.tar.gz
```

Set `COOKINGPUP_IMAGE=cookingpup:0.0.12` in `.env`, then run `docker compose up -d --no-build --pull never` from the project directory. For bundled Caddy, pull it with `docker compose --profile tls pull https` first and add `--profile tls` to the `up` command. For ARM64, choose the `arm64` archive and checksum. On Windows, use `Get-FileHash -Algorithm SHA256` and compare the output with the checksum file. On macOS, use `shasum -a 256 -c`.

## 4. First launch and verification

1. Check for `healthy` in `docker compose ps` and `{"ok":true}` from `/health`.
2. Send `/start`, open the Mini App, and configure portions, preferences, cooking days and equipment under **More → Profiles**.
3. Generate a menu, check the shopping list and open the cooking plan. Check shared access with a second allowed account.
4. If you connected an AI provider, request new ideas. The owner can view provider statistics in **More → Settings → AI settings**.

Use `docker compose logs --tail=100 app` for startup errors. After editing `.env`, recreate the app with `docker compose up -d --force-recreate app`. Add `--no-build --pull never` for a prebuilt image.

### Telegram commands

`/start` opens the kitchen, `/help` lists commands, `/menu` shows weekly meals, `/shop` shows groceries, `/cook` shows the cooking plan, and `/ideas` requests ideas from a configured AI provider. The owner sees `/update` on a VPS configured for Telegram updates.

## 5. Backup and update

SQLite is `/data/kitchen.sqlite3` in the `kitchen-data` volume. Use an online backup before upgrading:

```bash
docker compose exec -T app python -c "import sqlite3; s=sqlite3.connect('/data/kitchen.sqlite3'); d=sqlite3.connect('/tmp/backup.sqlite3'); s.backup(d); d.close(); s.close()"
docker compose cp app:/tmp/backup.sqlite3 ./backup.sqlite3
chmod 600 backup.sqlite3
docker compose exec -T app rm /tmp/backup.sqlite3
```

Keep `.env` and backups outside Git. To upgrade, use the new release tag and build again, or verify and load the new image and update `COOKINGPUP_IMAGE`. Keep the same Compose project to reuse the existing volume. `docker compose down` preserves the volume. `docker compose down --volumes` removes household data.

The Mini App displays the version bundled in the container. A newer release is shown when a host process writes a newer version to `latest-release.txt` beside SQLite. A Linux VPS with the [host updater](docs/host-updates.md) polls published releases every five minutes and supports owner confirmation in the bot’s private chat. A standard Compose installation supports manual updates.

## 6. Development and releases

This repository publishes stable snapshots. Development happens in a separate private repository. Published snapshots contain reviewed project files and exclude real household data, private settings and private commit history. Use a separate bot, Compose project, URL and volume for staging. Choose another `COOKINGPUP_HTTP_PORT` when both deployments share a host.

CI runs Python regressions, Chromium browser tests, Docker builds and a Compose smoke test with synthetic configuration. A `vX.Y.Z` tag publishes Linux amd64 and arm64 image archives with SHA-256 files. Releases increment through `v0.0.100`, followed by `v0.1.0`.

Project rights are retained by the owner. No separate license is specified.
