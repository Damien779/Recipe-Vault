# Recipe Vault

A desktop recipe app written in Python, built as a learning project.

## What it does now
- Opens a **Recipe Vault** window that lists every recipe saved in the database
- **Add Recipe**: opens a form for the name, category, servings, steps and ingredients. The name is required. Add ingredients one at a time (amount, unit, name) with the **Add** button; they're saved with the recipe when you click **Save**.
- **View**: double-click a recipe to open a window with its category, servings, ingredients and steps. Empty fields show `-`, and whole amounts show without a decimal (`2`, not `2.0`).
- **Edit**: select a recipe and click **Edit** to change it in the same form. You can add ingredients, or select one and click **Remove selected ingredient**.
- **Search**: type in the **Search** box above the list to filter recipes by name or category as you type. The list is sorted alphabetically.
- **Delete**: select a recipe and click Delete. It asks **Yes/No** first; Yes removes the recipe and its ingredients
- **Browse Online**: search [TheMealDB](https://www.themealdb.com/) for recipes by name (press Enter or click Search). Double-click a result to see its category, ingredients and instructions, then click **Save to Recipe Box** to copy it into your own recipes. Shows a message if nothing matches or you're offline.
- **Import from URL**: paste a recipe page's link and click **Add** (or press Enter). The app reads the standard recipe data that most recipe sites include, and saves the name, category, ingredients, steps and the link.
- **From file...**: some sites (like AllRecipes) block apps from downloading their pages. Open the recipe in your browser, press **Ctrl+S**, save it as "Webpage, HTML only", then click **From file...** in the Import window and pick that file.
- **Instructions**: a help window explaining every feature.

## Planned features
- **What can I make?**: enter the ingredients you have and see which recipes you can cook
- **Serving scaler** and grocery list

## Status
- **Database layer: done.** SQLite tables for recipes and ingredients, linked with a foreign key and cascade delete, plus functions to add, list, search, look up, update and delete them.
- **Recipe Box GUI: done.** The recipe list with search, the Add/Edit recipe form (with ingredients), the details window and Delete (with a Yes/No confirmation).
- **Browse Online: done.** Search TheMealDB, view a recipe and save it to the Recipe Box.
- **Import from URL: done.** Import from a link or from a page saved in your browser.
- **Next up:** What can I make?, a serving scaler, or a grocery list.

## Requirements
- Python 3 (uses the built-in `sqlite3`, `tkinter`, `json` and `os` modules)
- Two packages: `requests` (Browse Online and Import from URL) and `beautifulsoup4` (reading web pages):

```powershell
pip install -r requirements.txt
```

## Running it

```powershell
python recipe_vault.py
```

The first run creates `recipes.db` **in the same folder as `recipe_vault.py`**, no matter which folder you start the app from. That file holds your own recipes and is not committed to Git.

## Good to know
- Deleting a recipe is permanent once you click Yes. There's no undo, and `recipes.db` isn't in Git, so back it up yourself if your recipes matter.
- Recipes saved from TheMealDB keep each measure as text (like `200g` or `2 large`), and have no servings.
- Imported web recipes keep each ingredient line as written on the site (like `100g plain flour`).
- Some websites block apps (you'll see "error 403"). Use **From file...** for those, as described above.
- Servings must be a whole number (like `4`) and amounts a number (like `2` or `1.5`); typing letters shows a warning. Fractions like `1/2` aren't supported yet, so type `0.5`.
- If you change the table definitions (`SCHEMA`), delete `recipes.db` so it's rebuilt. `CREATE TABLE IF NOT EXISTS` skips tables that already exist, so changes don't apply to an existing database. This also deletes your saved recipes.

## Files
- `recipe_vault.py`: the app
- `requirements.txt`: Python packages to install (`requests`, `beautifulsoup4`)
- `schema.sql`: scratch copy of the table definitions (the app uses the copy inside `recipe_vault.py`)

Copyright (c) 2026 Damien Redd. All rights reserved.
