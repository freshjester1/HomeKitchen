# Changelog

## v0.0.16

- Предпросмотр трёх меню рассчитывается без блокировки записи покупок и запасов. История цен загружается при раскрытии товара в покупках.
- ИИ-подбор из запасов показывает блюда с доступными ингредиентами и отмечает, что нужно докупить. При пустых свободных запасах запрос к провайдеру не отправляется.
- Подтверждение обновления в Telegram показывает приём запроса, установку и результат. Для промежуточного статуса нужен актуальный скрипт обновления на Linux-хосте.

### English

- Comparing menu options no longer holds the shopping and pantry write lock during calculation. Price history loads when a shopping item is expanded.
- AI pantry suggestions use available ingredients and show what still needs to be bought. Empty free stock skips the provider request.
- The Telegram confirmation tracks when an update is queued, installing, and completed. The installation status requires the current Linux host update script.

## v0.0.15

- Подбор из запасов показывает рецепты, для которых дома есть хотя бы часть нужных продуктов. Первыми идут блюда без покупок, затем варианты с большим покрытием из свободных запасов.
- В списке сразу видно, сколько продуктов нужно докупить. Если подходящих блюд мало, приложение показывает только найденные варианты.
- Партию можно убрать, сохранив количество 0. Продукт исчезает из запасов после удаления последней партии.

### English

- Pantry suggestions require available stock for at least one ingredient. Recipes that need no shopping come first, followed by recipes that use more of the available stock.
- The list shows how many products still need to be bought and can return fewer options than requested.
- Set a batch quantity to zero to remove it. Products disappear from pantry stock when their last batch is removed.

## v0.0.14

- В Telegram остаются `/start` и `/update` для владельца на сервере с настроенными обновлениями. Меню, покупки, готовка и идеи находятся в мини-приложении под кнопкой «Кухня».
- После сохранения мини-приложение показывает короткое уведомление по действию. Оно плавно появляется и исчезает. При ошибке остаётся сообщение с причиной.

### English

- Telegram shows `/start` and, on hosts with updates enabled, `/update` for the owner. Meals, shopping, cooking, and ideas are available from the Kitchen button.
- Successful changes show a brief, action-specific notice. Errors remain visible with their details.

## v0.0.13

- Английский заголовок Mini App — HomeKitchen. Русский заголовок — «Наша кухня».
- Обновлены ссылки после переименования публичного репозитория. При исчерпании лимита REST API сервер проверяет публичную страницу релиза и Git-тег с проверкой SHA-256 архива.

### English

- The English Mini App title is HomeKitchen. The Russian title stays «Наша кухня».
- Update checks support the renamed public repository and fall back to the public release page and Git tag during REST API rate limiting.

## v0.0.12

- Справка `/help`, кнопка «Команды» и список команд в меню Telegram. Команда обновления доступна владельцу на настроенном VPS.
- В Compose можно задать отдельный локальный порт, чтобы запустить тестовый экземпляр рядом с рабочим.
- README выделяет самостоятельную сборку из исходников и поясняет назначение необязательного Docker-архива и файла SHA-256.

### English

- Telegram command menu, `/help` and a help button. The update command is shown to the owner on a configured VPS.
- Configurable loopback port for running an independent test instance.
- Self-build instructions remain the default. The release image and its SHA-256 file are optional for manual installations.

## v0.0.11

- Linux VPS самостоятельно проверяет публичный GitHub Release и сообщает доступную версию Mini App.
- Владелец может установить готовый Docker-образ через подтверждение в личном чате с ботом. Предусмотрены проверка архива, резервная копия и откат при сбое.
- Compose проверяется на Linux amd64 и arm64. Добавлены готовые образы обеих архитектур и инструкции для Windows, Ubuntu и macOS.

### English

- Public release checks and owner-confirmed Telegram updates on a configured Linux host.
- Prebuilt amd64 and arm64 images, Compose checks for both architectures, and platform-specific installation notes.

## v0.0.10

- Пятая вкладка «Ещё» открывает рецепты, профили, статистику и настройки. План готовки открывается с экранов «Сегодня» и «Меню».
- Исправлено выравнивание карточек и добавлено крупное квадратное фото в раскрытом рецепте.
- «Не люблю» объединяет оба прежних списка. Общие настройки кухни стали компактнее и получили выбор оборудования.
- В отдельном разделе настроек доступны уведомления, язык и три режима оформления. Выбранная вкладка заметнее в светлой теме.
- Недельный бюджет задаётся при генерации. В списках продуктов отображаются заглавные начальные буквы.

### English

- The fifth tab, More, opens recipes, profiles, statistics and settings. The cooking plan is available from Today and Menu.
- Aligned meal cards and enlarged recipe photos.
- Unified dislikes, compact kitchen settings, equipment selection, and a separate settings screen for notifications, language and theme.
- Weekly budgets are entered during menu generation. Ingredient labels start with a capital letter.

## v0.0.9

- Выделены каталог и версионированная миграция SQLite; добавлены индексы, кэширование каталога и графиков, метрики API.
- Предпросмотр трёх вариантов меню и выбор подходящего, защита начатой готовки от замены.
- Подбор рецептов из свободных запасов с фильтрами порций, бюджета и времени; добавление недостающих продуктов, приготовление нескольких блюд вне меню и списание запасов.
- Учёт пассивных шагов в расписании и уведомления Telegram по таймерам.
- Минимальные запасы, подтверждаемое пополнение и указание магазина.
- Запрос новых рецептов к ИИ с учётом свободных запасов и оборудования, подтверждение перед сохранением.
- Настраиваемые дни готовки и приёмы пищи, первоначальная настройка, перенос параметров кухни, английские подписи основных элементов интерфейса.
- Регрессионные проверки и автоматизированный браузерный сценарий для мобильного и настольного экрана.

### English

- Versioned database migration, catalog and schedule caching, API metrics, menu option comparison, and started-batch protection.
- Free-stock recipes with filters, shopping and spontaneous cooking, minimum stock, passive cooking steps, and Telegram timers.
- Stock-based AI suggestions, flexible cooking days and meals, settings transfer, initial setup and English labels for main controls.
- Regression and mobile/desktop browser tests.

## v0.0.8

- Редактирование отдельных обедов и ужинов, обмен и пропуск приёмов пищи.
- Партии запасов, сроки годности и использование ближайших сроков в первую очередь.
- Учёт фактических цен покупок и история цен.
- Подбор меню с учётом разнообразия, предпочтений, запасов и готовых порций.
- Защита от одновременного изменения состояния и сохранение ввода при синхронизации.
- Статистика расходов, готовых порций и времени готовки.
- Избранное, фильтры, редактирование собственных рецептов и приватные фотографии.
- Подбор блюд из запасов с минимальными закупками, без запросов к ИИ.
- Настраиваемая валюта и диапазон бюджета.

### English

- Individual meal editing, swaps and skips; inventory lots and expiry; learned purchase pricing; diverse meal planning and pooled leftovers.
- Optimistic synchronization, cooking statistics, recipe favorites, editing and private photo uploads.
- Stock-based recipe suggestions with minimum shopping and configurable currency and budget.

## v0.0.7

- Профиль: выбор предпочтений из каталога с поиском, группами, выбранными элементами и сохранением старых записей; произвольные новые названия отклоняются.
- История: выбор нескольких записей и подтверждённое удаление из видимого списка с сохранением связанных готовых порций, расходов и учёта повторов.
- Синхронизация: автоматический повтор после неудачной первой загрузки, таймаут, конкретные сообщения при 403/429/5xx, сохранение последнего состояния и исчезновение сообщения после восстановления связи.

### English

- Catalog-only preference selection, searchable groups, selected chips and legacy preference retention.
- Bulk history removal with confirmation while retaining prepared meals, spending and repeat prevention.
- Initial connection retries and clearer synchronization errors with timeouts and automatic recovery.

## v0.0.6

- Репозиторий разделён на `app/`, `app/recipes/`, `app/web/`, `tests/`, `scripts/`, `ops/`, `docs/` и `photos/`; обновлены сборка Docker и CI.

- Бюджет 0–15 000 ₽ перед генерацией с проверкой реальной доступности по ценам упаковок, ориентировочным ценам отдельных продуктов и доступным запасам.
- Успешная синхронизация больше не занимает место на экране; отображаются проблемы связи.

- Единая визуальная система Mini App: шрифты, заголовки, интервалы, поля, раскрывающиеся блоки и стрелки.
- Кнопки отметки покупки и стрелки выровнены в фиксированных колонках на мобильных и настольных экранах.

### English

- Consistent typography, spacing, fields, disclosure controls and chevrons.
- Aligned shopping controls with fixed columns at mobile and desktop widths.

## v0.0.5

- Исправлен аварийный перезапуск Telegram-бота после напоминаний, из-за которого Mini App возвращал 504. Добавлены проверка цикла polling и контроль свежести связи Telegram.
- Замороженные полные порции учитываются при составлении меню, уменьшая свежую закупку и количество порций для готовки; резервирование и употребление используют исходную запись порции.
- Исправления адаптивного интерфейса и карточек готовых порций.
- GitHub Actions публикует релиз с готовым Docker-образом linux/amd64 и SHA256; сценарий обновления загружает образ, проверяет версию и коммит и выполняет `docker load` без сборки приложения на VPS.

### English

- Fixed Telegram polling crash after reminders and added polling health and regression checks.
- Complete frozen meals reduce new cooking/shopping while retaining original portion records.
- Responsive UI improvements and compact prepared-meal cards.
- GitHub Actions publishes a prebuilt linux/amd64 Docker image with SHA256; deployment validates the image and loads it without building on the VPS.

## v0.0.4

- Независимые черновики недель с подтверждением и переходом в понедельник. Шесть режимов генерации и закрепление блюд.
- Учёт оставшейся потребности после готовки, частичные покупки, альтернативные упаковки, дополнительные покупки, движение запасов и сроки годности.
- Готовые порции доступны после смены меню, поддерживаются частичное употребление, перенос даты и место хранения.
- Пять вкладок, выбор предпочтений из каталога, группировка покупок, копирование списка, распределение по сеансам.
- Расписание шагов с ограничениями оборудования и числа готовящих, персональные уведомления и статистика.
- Диагностика HTTP и базы, индексы, исключение отклонённых AI-идей, расширенные регрессионные проверки.

## v0.0.3

- 100 рецептов: расширенный каталог и дополнительные блюда из свежего тунца, рыбы, круп, бобовых и овощей.
- Подробные инструкции приготовления, маринады, шаги с безопасными температурами; открытие рецепта прямо из меню.
- Выбор продуктов из единого каталога, единицы измерения из рецептов, сопоставление прежних названий, приоритет запасов.
- Предпросмотр истории с проверкой текущих исключений перед восстановлением.
- Индикатор версии и доступного обновления, ленивые изображения, уменьшение запросов при открытии.
- Исправленные и новые индивидуальные фотографии.

## v0.0.2

- Адаптивная синхронизация Mini App: 5 секунд при работе, 15 секунд в простое, пауза в скрытой вкладке.
- Сценарии обслуживания VPS: мониторинг диска, RAM, swap, нагрузки, SQLite, сертификата и перезапусков.
- Ограниченное хранение образов, архивов и снимков перед обновлением; проверка свободного места.

## v0.0.1

- Telegram-бот и Mini App для домашнего планирования питания.
- 52 рецепта и индивидуальные изображения, меню на 7 дней, 2–6 блюд и две готовки.
- Настраиваемый состав семьи, размер порций, предпочтения, бюджет и расписание.
- Общие покупки, упаковки, запасы, приготовление, оценки и история.
- Опциональные AI-провайдеры с резервированием ключей, паузами и уведомлениями.
- Docker Compose, локальное хранение SQLite, контроль доступа и проверки CI.
