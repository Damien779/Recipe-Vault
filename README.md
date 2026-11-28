# Recipe Vault

A desktop recipe app written in Python, built as a learning project.

## What it does now
- Opens a **Recipe Vault** window that lists every recipe saved in the database
- **Add Recipe**: opens a form for the name, category, servings, steps and ingredients. The name is required. Add ingredients one at a time (amount, unit, name) with the **Add** button; they're saved with the recipe when you click **Save**.
- **View**: double-click a recipe to open a window with its category, servings and steps. Empty fields show `-`.
- **Delete**: select a recipe and click Delete. It asks **Yes/No** first; Yes removes the recipe and its ingredients

## Planned features
- **Recipe Box**: edit and search your own recipes, and show ingredients in the details window
- **What can I make?**: enter the ingredients you have and see which recipes you can cook
- **Browse Online**: search recipes from TheMealDB and save them to your Recipe Box
- **Import from URL**: pull a recipe from a public recipe web page
- **Serving scaler** and grocery list

## Status
- **Database layer: done.** SQLite tables for recipes and ingredients, linked with a foreign key and cascade delete, plus functions to add, list, look up and delete them.
- **Recipe Box GUI: in progress.** The recipe list, Add Recipe form (with ingredients), details window and Delete button (with a Yes/No confirmation) work. Next up: showing ingredients in the details window, then editing and search.

## Requirements
- Python 3. It uses the built-in `sqlite3`, `tkinter` and `os` modules, so there's nothing extra to install yet.

## Running it

```powershell
python recipe_vault.py
```

The first run creates `recipes.db` **in the same folder as `recipe_vault.py`**, no matter which folder you start the app from. That file holds your own recipes and is not committed to Git.

## Good to know
- Deleting a recipe is permanent once you click Yes. There's no undo, and `recipes.db` isn't in Git, so back it up yourself if your recipes matter.
- Servings must be a whole number (like `4`) and amounts a number (like `2` or `1.5`); typing letters shows a warning. Fractions like `1/2` aren't supported yet, so type `0.5`.
- If you change the table definitions (`SCHEMA`), delete `recipes.db` so it's rebuilt. `CREATE TABLE IF NOT EXISTS` skips tables that already exist, so changes don't apply to an existing database. This also deletes your saved recipes.

## Files
- `recipe_vault.py`: the app
- `schema.sql`: scratch copy of the table definitions (the app uses the copy inside `recipe_vault.py`)

Copyright (c) 2026 Damien Redd. All rights reserved.
