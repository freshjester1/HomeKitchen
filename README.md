# CookingPup

**Русский** · [English](README.en.md)

CookingPup — Telegram-бот и Mini App для домашнего меню, покупок, запасов и готовки. Один экземпляр обслуживает одну кухню. Стабильная версия — **v0.0.11**.

## Как выглядит приложение

Скриншоты сняты с работающей v0.0.10 на отдельной учебной кухне. Нижние вкладки открывают **Сегодня**, **Меню**, **Покупки**, **Запасы** и **Ещё**. План готовки доступен из «Сегодня» и «Меню». Рецепты, профили, статистика и настройки находятся в «Ещё».

| Сегодня | Меню | Покупки |
| --- | --- | --- |
| <img src="docs/screenshots/today.png" width="230" alt="Сегодня и переход к готовке"> | <img src="docs/screenshots/menu.png" width="230" alt="Выбор недели, количества блюд и бюджета"> | <img src="docs/screenshots/shopping.png" width="230" alt="Список покупок и оценка стоимости"> |

| Карточка рецепта | План готовки | Настройки кухни |
| --- | --- | --- |
| <img src="docs/screenshots/recipe.png" width="230" alt="Крупное фото рецепта и ингредиенты"> | <img src="docs/screenshots/cooking.png" width="230" alt="Экран подготовки и расписания готовки"> | <img src="docs/screenshots/kitchen-settings.png" width="230" alt="Дни готовки, приёмы пищи и оборудование"> |

- **Меню.** От 1 до 12 человек, от 1 до 7 дней готовки, завтрак, обед и ужин по выбору. Сравнение трёх вариантов меню, ограничение бюджета и редактирование отдельных приёмов пищи.
- **Покупки и запасы.** Общий список с учётом остатков и фасовок, партии со сроками годности, учёт фактических цен, подбор блюд из свободных запасов.
- **Готовка и рецепты.** 100 базовых рецептов с фото, собственные рецепты, параллельное расписание, таймеры в Telegram и учёт готовых порций.
- **ИИ по запросу.** Groq, OpenRouter и Cloudflare Workers AI предлагают новые рецепты. Планировщик, оценки закупок и подбор по существующему каталогу работают локально.

[Схемы приложения](docs/architecture.md) · [Безопасность](SECURITY.md) · [История версий](CHANGELOG.md)

## 1. Что нужно для развёртывания

- Сервер с [Docker Engine и Docker Compose v2](https://docs.docker.com/engine/install/). Для разработки подойдёт Docker Desktop.
- Собственный бот, созданный через [@BotFather](https://t.me/BotFather), и числовые Telegram ID участников.
- Внешний HTTPS-адрес для Mini App. Проект включает Caddy для своего домена. Существующий HTTPS-прокси также подходит. Бот получает обновления через исходящие запросы Telegram.

Приложение, SQLite, каталог и опциональный HTTPS-прокси запускаются из Compose. Токен, ID и адрес каждый владелец задаёт в локальном `.env`, который Compose передаёт контейнеру при запуске. SQLite, параметры кухни и пользовательские фото хранятся в именованном томе.

| Хост | Как запускать |
| --- | --- |
| Ubuntu и другие поддерживаемые Linux | Docker Engine и Compose v2. Образ `amd64` или `arm64` под архитектуру сервера. |
| Windows | Docker Desktop в режиме **Linux containers**, например с WSL 2. Для x64 скачайте `amd64`, для поддерживаемого Windows on Arm — `arm64`. |
| macOS | Docker Desktop для Intel (`amd64`) или Apple Silicon (`arm64`). |

Во всех трёх случаях это Linux-контейнер. Telegram Mini App по-прежнему нужен HTTPS-адрес, доступный устройствам участников.

## 2. Скачайте проект и создайте `.env`

```bash
git clone https://github.com/freshjester1/CookingPup-public.git
cd CookingPup-public
git checkout v0.0.11
cp .env.example .env
chmod 600 .env
```

В PowerShell для копирования используйте `Copy-Item .env.example .env`. Откройте `.env` локальным редактором и подставьте свои значения. Пример с вымышленными ID:

```dotenv
TELEGRAM_BOT_TOKEN=
MINI_APP_URL=https://kitchen.example.org
KITCHEN_OWNER_ID=10001
KITCHEN_MEMBERS='{"10001":"Участник 1","10002":"Участник 2"}'
KITCHEN_PEOPLE=3
TZ=Europe/Moscow
```

| Параметр | Что указать |
| --- | --- |
| `TELEGRAM_BOT_TOKEN` | Токен своего бота из @BotFather |
| `MINI_APP_URL` | Внешний HTTPS origin, например `https://kitchen.example.org`. Укажите порт, если он нестандартный. Путь и query-параметры не нужны |
| `KITCHEN_OWNER_ID` | Числовой Telegram ID из списка `KITCHEN_MEMBERS` |
| `KITCHEN_MEMBERS` | JSON-объект `{"числовой_id":"Имя"}` в одинарных кавычках. До 12 разрешённых аккаунтов с разными именами |
| `KITCHEN_PEOPLE` | Начальное число едоков. От числа аккаунтов до 12. У едоков без аккаунта обычный размер порции |
| `TZ` | Часовой пояс сервера для календаря и напоминаний, например `Europe/Moscow` |
| `PUBLIC_DOMAIN` | Домен для профиля `tls` в Compose, без `https://` |

Чтобы узнать ID, участники могут отправить `/start` своему новому боту. До запуска контейнера вызовите [`getUpdates`](https://core.telegram.org/bots/api#getupdates) локально и прочитайте `message.from.id`. Храните ответ и токен у себя. Для одного токена запускайте один экземпляр бота.

**Опциональные параметры.** `KITCHEN_CURRENCY` задаёт валюту, `KITCHEN_DEFAULT_BUDGET` — исходное значение бюджета, `KITCHEN_MAX_BUDGET` — верхнюю границу поля при генерации. `KITCHEN_REFERENCE_PRICES=auto` включает ориентиры для рублей. При другой валюте внесите локальные цены упаковок в приложении.

Ключи ИИ можно оставить пустыми. Для подключения заполните `GROQ_API_KEY` или `OPENROUTER_API_KEY` либо пару `CLOUDFLARE_API_TOKEN` и `CLOUDFLARE_ACCOUNT_ID`. Суффикс `_2` у Groq и OpenRouter позволяет задать резервный ключ. Учитывайте лимиты и условия аккаунта выбранного провайдера.

## 3. Запустите Docker Compose

**Если HTTPS-прокси уже есть**, направьте его на `http://127.0.0.1:8765` и запустите приложение:

```bash
docker compose config --quiet
docker compose up -d --build
docker compose ps
curl -fsS http://127.0.0.1:8765/health
```

Контейнер публикует порт 8765 только на loopback хоста. Публичный трафик принимает HTTPS-прокси.

**Если HTTPS-прокси ещё нет**, направьте домен на VPS, добавьте его в `PUBLIC_DOMAIN` и установите совпадающий HTTPS-адрес в `MINI_APP_URL`. Убедитесь, что порты TCP 80 и 443 доступны и свободны. Затем запустите встроенный [Caddy](https://caddyserver.com/docs/automatic-https):

```bash
docker compose --profile tls config --quiet
docker compose --profile tls up -d --build
docker compose --profile tls ps
curl -fsS https://kitchen.example.org/health
```

### Запуск из готового образа вместо сборки

Скачайте из [релиза v0.0.11](https://github.com/freshjester1/CookingPup-public/releases/tag/v0.0.11) архив и файл `.sha256` в одну папку. Выполните в ней:

```bash
sha256sum -c cookingpup-0.0.11-linux-amd64.tar.gz.sha256
docker load -i cookingpup-0.0.11-linux-amd64.tar.gz
```

Впишите `COOKINGPUP_IMAGE=cookingpup:0.0.11` в `.env`. Из папки проекта запустите `docker compose up -d --no-build --pull never`. Для встроенного Caddy сначала выполните `docker compose --profile tls pull https`, затем добавьте `--profile tls` к команде `up`. Для ARM64 замените `amd64` на `arm64` в имени архива и файла суммы. Для проверки архива на Windows используйте `Get-FileHash -Algorithm SHA256`, на macOS — `shasum -a 256 -c` и сравните с `.sha256`.

## 4. Первый запуск и проверка

1. Дождитесь статуса `healthy` в `docker compose ps`. Локальный и внешний `/health` должны вернуть `{"ok":true}`.
2. Отправьте своему боту `/start` и нажмите «Открыть приложение». Настройте **«Ещё» → «Профили»**: предпочтения, порции, дни готовки и оборудование.
3. Откройте **«Меню»**, выберите неделю, число блюд и бюджет, затем сформируйте меню. Проверьте разделы покупок и готовки.
4. Во втором разрешённом аккаунте проверьте общий список. Участники, которых нет в `KITCHEN_MEMBERS`, не получат доступ к данным кухни.
5. При подключённом ИИ запросите новые блюда. Статистика провайдеров доступна владельцу в **«Ещё» → «Настройки» → «Настройки ИИ»**.

`docker compose logs --tail=100 app` показывает ошибки запуска. После правок `.env` пересоздайте контейнер командой `docker compose up -d --force-recreate app`, сохраняя тот же том. При использовании готового образа добавьте `--no-build --pull never`.

## 5. Данные и обновления

SQLite находится в томе `kitchen-data` по пути `/data/kitchen.sqlite3` внутри контейнера. Для согласованной резервной копии на работающем экземпляре:

```bash
docker compose exec -T app python -c "import sqlite3; s=sqlite3.connect('/data/kitchen.sqlite3'); d=sqlite3.connect('/tmp/backup.sqlite3'); s.backup(d); d.close(); s.close()"
docker compose cp app:/tmp/backup.sqlite3 ./backup.sqlite3
chmod 600 backup.sqlite3
docker compose exec -T app rm /tmp/backup.sqlite3
```

Храните `.env` и копии базы отдельно от Git. Чтобы обновиться, сохраните копию, получите новый стабильный тег и заново выполните выбранный способ запуска. Для готового образа загрузите новый архив, проверьте SHA-256 и обновите `COOKINGPUP_IMAGE`. Используйте прежнюю папку Compose или прежнее имя проекта, чтобы Compose подключил тот же том. Команда `docker compose down` сохраняет именованный том, а `docker compose down --volumes` удаляет данные кухни.

Версия в заголовке Mini App берётся из образа. Показ доступной версии зависит от файла `latest-release.txt` рядом с базой. На Linux VPS со [службой обновлений](docs/host-updates.md) версия проверяется каждые пять минут. Владелец может установить её в личном чате бота после подтверждения. Стандартный Compose подходит для ручного обновления.

## 6. Разработка и релизы

Этот репозиторий содержит стабильные снимки. Разработка проходит в отдельном приватном репозитории. При публикации переносятся проверенные файлы проекта. Рабочие данные, `.env`, закрытые ключи, история приватных коммитов и приватные рецепты в снимок не входят.

CI запускает регрессионные Python-тесты, проверку Mini App в Chromium, сборку Docker и проверку запуска Compose на тестовых данных. Тег `vX.Y.Z` публикует release с архивами Linux amd64 и arm64 и SHA-256. После `v0.0.10` увеличивается последний номер до `v0.0.100` включительно, затем идёт `v0.1.0`.

Права на проект сохраняются у владельца. Отдельная лицензия не указана.
