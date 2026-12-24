# HomeKitchen

[Русский](README.md) · **English**

HomeKitchen is a self-hosted Telegram bot and Mini App for weekly meals, groceries, and cooking. Everyone in the household shares one menu and shopping list. One deployment serves one household.

## How it works

1. **Set up your kitchen.** Choose how many people eat, their preferences, meal types, cooking days, and equipment.
2. **Plan your week.** Pick the week, number of dishes, and budget. The planner uses pantry stock and filters out excluded ingredients. You can swap individual dishes.
3. **Shop for what you need.** The app subtracts ingredients you already have and calculates what to buy. The estimate uses package prices and sizes.
4. **Cook in batches.** Follow the recipe steps and use the cooking schedule to see which tasks can run in parallel.

Find dishes from pantry stock or ask an AI provider for new recipe ideas. Planning from the catalog, shopping calculations, and cooking schedules work without AI credentials. The interface supports English, while recipe content and some messages are in Russian.

| Today | Menu | Cooking plan |
| --- | --- | --- |
| <img src="docs/screenshots/today.png" width="230" alt="Today's meals"> | <img src="docs/screenshots/menu.png" width="230" alt="Weekly menu options"> | <img src="docs/screenshots/cooking.png" width="230" alt="Cooking steps and schedule"> |

## Get started

1. Create your bot with [@BotFather](https://t.me/BotFather).
2. Set up Telegram access and HTTPS, then run Docker Compose on Linux, Windows, or macOS. [Step-by-step guide](docs/setup.en.md)
3. Send `/start` to your bot in a private chat, then open the Mini App.

[Releases](https://github.com/freshjester1/HomeKitchen/releases) · [Architecture](docs/architecture.md) · [Security](SECURITY.md) · [Changelog](CHANGELOG.md)
