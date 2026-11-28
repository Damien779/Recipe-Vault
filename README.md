# Recipe Vault

A desktop recipe app written in Python, built as a learning project.

## What it does now
- Opens a **Recipe Vault** window that lists every recipe saved in the database
- **Delete**: select a recipe and click Delete to remove it (its ingredients are removed with it)

## Planned features
- **Recipe Box**: add, view, edit and search your own recipes
- **What can I make?**: enter the ingredients you have and see which recipes you can cook
- **Browse Online**: search recipes from TheMealDB and save them to your Recipe Box
- **Import from URL**: pull a recipe from a public recipe web page
- **Serving scaler** and grocery list

## Status
- **Database layer: done.** SQLite tables for recipes and ingredients, linked with a foreign key and cascade delete, plus functions to add, list and delete them.
- **Recipe Box GUI: in progress.** The recipe list and Delete button work. An Add Recipe form is next.

## Requirements
- Python 3. It uses the built-in `sqlite3` and `tkinter` modules, so there's nothing extra to install yet.

## Running it
From this folder:

```powershell
python recipe_vault.py
```

The first run creates `recipes.db` in this folder. That file holds your own recipes and is not committed to Git. Until the Add Recipe form exists, the list starts empty. To add test recipes, uncomment the two `add_recipe(...)` lines near the bottom of `recipe_vault.py`, run it once, then comment them out again.

## Good to know
- Deleting a recipe is permanent. There's no undo yet.
- If you change the table definitions (`SCHEMA`), delete `recipes.db` so it's rebuilt. `CREATE TABLE IF NOT EXISTS` skips tables that already exist, so changes don't apply to an existing database. This also deletes your saved recipes.

## Files
- `recipe_vault.py`: the app
- `schema.sql`: scratch copy of the table definitions (the app uses the copy inside `recipe_vault.py`)

Copyright (c) 2026 Damien Redd. All rights reserved.
