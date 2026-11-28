# Recipe Vault

A desktop recipe app written in Python, built as a learning project.

## Planned features
- **Recipe Box**: save, view, edit, delete and search your own recipes
- **What can I make?**: enter the ingredients you have and see which recipes you can cook
- **Browse Online**: search recipes from TheMealDB and save them to your Recipe Box
- **Import from URL**: pull a recipe from a public recipe web page
- **Serving scaler** and grocery list

## Status
The database layer is done: SQLite tables for recipes and ingredients (linked with a foreign key and cascade delete), plus functions to add, list and delete them. The tkinter GUI is next.

## Requirements
- Python 3 (uses the built-in `sqlite3` module; no extra packages yet)

## Running it
From this folder:

```powershell
python recipe_vault.py
```

The first run creates `recipes.db` in this folder. That file holds your own recipes and is not committed to Git.

## Files
- `recipe_vault.py`: the app
- `schema.sql`: scratch copy of the table definitions (the app uses the copy inside `recipe_vault.py`)

Copyright (c) 2026 Damien Redd. All rights reserved.
