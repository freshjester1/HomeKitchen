# HomeKitchen

[Русский](README.md) · **English**

HomeKitchen is a self-hosted Telegram bot and Mini App for weekly meals, groceries, and cooking. Everyone in the household shares one menu and shopping list. One deployment serves one household.

## How it works

1. **Set up your kitchen.** Choose how many people eat, their preferences, meal types, cooking days, and equipment.
2. **Plan your week.** Pick the week, number of dishes, and budget. The planner uses pantry stock and filters out excluded ingredients. You can swap individual dishes.
3. **Shop for what you need.** The app subtracts ingredients you already have and calculates what to buy. The estimate uses package prices and sizes.
4. **Cook in batches.** Follow the recipe steps and use the cooking schedule to see which tasks can run in parallel.

## What HomeKitchen can do

| Section | Features |
| --- | --- |
| **Today** | See today’s meals, the next cooking session, and shopping progress. Keep track of portions eaten. |
| **Weekly menu** | Plan this week or next week, set the number of dishes and a budget, and compare three options. Keep selected dishes, avoid repeats from the previous week, and replace, swap, or skip individual meals. Save next week’s menu as a draft and confirm it later. |
| **Shopping** | Share a grouped shopping list based on stock, package sizes, and prices. Add extras, check off purchases, transfer them to the pantry, and log actual spending. |
| **Pantry** | Track products, quantities, batches, expiry dates, minimum stock, and cooked portions. Find dishes that need little extra shopping, add missing ingredients to the list, and deduct ingredients after cooking. |
| **Cooking** | Follow ingredients, marinades, and step-by-step instructions. See which tasks can run in parallel based on available equipment and cooks, assign tasks, check off steps, and set timers with Telegram notifications. |
| **Recipes** | Browse 100 base recipes with photos, save favorites, add ratings, and create recipes. Review AI suggestions before adding them to the catalog. |
| **History and statistics** | Preview, restore, or delete past menus. Compare planned and actual spending, and see which dishes were cooked and ingredients used. |
| **Profiles and settings** | Configure a household of 1–12 people, personal preferences and portion sizes, meal types, cooking days, and equipment. Choose a language and theme, transfer kitchen settings, and manage reminders for menus, shopping, cooking, expiry dates, and updates. |
| **AI and updates** | Request recipe ideas, including dishes based on pantry stock. The owner can view AI provider usage and confirm updates in Telegram on a configured Linux server. |

Catalog planning, shopping calculations, and cooking schedules work without AI credentials. The interface supports English, while recipe content and some messages are in Russian.

## Screenshots

| Today | Menu | Cooking plan |
| --- | --- | --- |
| <img src="docs/screenshots/today.png" width="230" alt="Today's meals"> | <img src="docs/screenshots/menu.png" width="230" alt="Weekly menu options"> | <img src="docs/screenshots/cooking.png" width="230" alt="Cooking steps and schedule"> |

| Shopping | Recipe card | Kitchen settings |
| --- | --- | --- |
| <img src="docs/screenshots/shopping.png" width="230" alt="Shared shopping list and estimated cost"> | <img src="docs/screenshots/recipe.png" width="230" alt="Recipe photo and ingredients"> | <img src="docs/screenshots/kitchen-settings.png" width="230" alt="Cooking days, meal types, and equipment"> |

## Get started

1. Create your bot with [@BotFather](https://t.me/BotFather).
2. Set up Telegram access and HTTPS, then run Docker Compose on Linux, Windows, or macOS. [Step-by-step guide](docs/setup.en.md)
3. Send `/start` to your bot in a private chat, then open the Mini App.

[Releases](https://github.com/freshjester1/HomeKitchen/releases) · [Security](SECURITY.md) · [Changelog](CHANGELOG.md)
