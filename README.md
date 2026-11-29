# Recipe Vault

A desktop recipe app written in Python, built as a learning project.

## What it does now
- Opens a **Recipe Vault** window that lists every recipe saved in the database, with the main buttons in two columns below the list
- Uses a warm farmhouse-style interface with cream, beige, tomato-red and brown colors, and its own recipe-card icon on every window
- Opens every window centered over the main window, sized to fit on the screen
- **Add Recipe**: opens a form for the name, category, servings, steps and ingredients. The name is required. Add ingredients one at a time (amount, unit, name) with the **Add** button; they're saved with the recipe when you click **Save**.
- **View**: double-click a recipe to open a window with its category, ingredients and steps. Empty fields show `-`, and whole amounts show without a decimal (`2`, not `2.0`).
- **Serving scaler**: in the recipe window, change the **Servings** box and every amount updates (4 → 6 servings turns `1 lb` into `1 1/2 lb`). Recipes without servings show a **Batches** box instead (0.5 = half, 2 = double).
- **Scrolling**: long recipe windows (your recipes and Browse Online results) scroll with a scrollbar or the mouse wheel instead of growing taller than the screen.
- **Print**: from the recipe window, click **Print** to send a text copy containing the currently scaled ingredients and steps to the default printer.
- **Edit**: select a recipe and click **Edit** to change it in the same form. You can add ingredients, or select one and click **Remove selected ingredient**.
- **Search**: type in the **Search** box above the list to filter recipes by name or category as you type. The list is sorted alphabetically.
- **Delete**: select a recipe and click Delete. It asks **Yes/No** first; Yes removes the recipe and its ingredients
- **Browse Online**: search [TheMealDB](https://www.themealdb.com/) for recipes by name (press Enter or click Search). Double-click a result to see its category, ingredients and instructions, then click **Save to Recipe Box** to copy it into your own recipes. Shows a message if nothing matches or you're offline.
- **Import from URL**: paste a recipe page's link and click **Add** (or press Enter). The app reads the standard recipe data that most recipe sites include, and saves the name, category, ingredients, steps and the link.
- **From file...**: some sites (like AllRecipes) block apps from downloading their pages. Open the recipe in your browser, press **Ctrl+S**, save it as "Webpage, HTML only", then click **From file...** in the Import window and pick that file.
- **What can I make?**: type the ingredients you have (like `eggs, flour, milk`) and see your recipes ranked by how few ingredients you're missing. Salt, pepper and water can be ignored with a checkbox. Double-click a result to open it.
- **Grocery List**: select several recipes and click **Make list** to combine their ingredients into one shopping list (matching ingredients are added together, like `50 ml` + `300 ml` milk = `350 ml`). **Copy** it or **Save as...** a text file.
- **Instructions**: a help window explaining every feature.
- **About**: shows the version, the author and a clickable link to this GitHub page.

## Planned features
- **Favorites**: star recipes and filter the list to just those

## Status
- **Database layer: done.** SQLite tables for recipes and ingredients, linked with a foreign key and cascade delete, plus functions to add, list, search, look up, update and delete them.
- **Recipe Box GUI: done.** The recipe list with search, the Add/Edit recipe form (with ingredients), the details window and Delete (with a Yes/No confirmation).
- **Browse Online: done.** Search TheMealDB, view a recipe and save it to the Recipe Box.
- **Import from URL: done.** Import from a link or from a page saved in your browser.
- **What can I make?, serving scaler, grocery list: done.**
- **Interface formatting: done.** The app uses a consistent farmhouse-style theme across ttk controls, list boxes, text fields and scrollbars, a two-column button layout, centered windows and a custom icon.
- **Windows .exe: done.** Packaged with PyInstaller, with the icon and version details built in.
- **Next up:** favorites.

## Requirements
- Python 3 on Windows (uses the built-in `sqlite3`, `tkinter`, `json`, `os`, `re`, `sys`, `tempfile` and `webbrowser` modules)
- Two packages: `requests` (Browse Online and Import from URL) and `beautifulsoup4` (reading web pages):

```powershell
pip install -r requirements.txt
```

## Running it

```powershell
python recipe_vault.py
```

The first run creates `recipes.db` beside the app:
- When running the Python script, beside `recipe_vault.py`
- When running a packaged executable, beside the `.exe`

The location does not depend on the terminal's current working directory. The database holds your own recipes and is not committed to Git.

## Building the .exe

The app can be packaged as a single Windows program with [PyInstaller](https://pyinstaller.org/), so it runs on a PC without Python installed:

```powershell
pip install pyinstaller
pyinstaller --noconfirm --onefile --windowed --name "Recipe Vault" --icon recipe_vault.ico --add-data "recipe_vault.ico;." --version-file version_info.txt recipe_vault.py
```

- `--noconfirm` replaces the previous build without asking
- `--onefile` packs everything into one `.exe`
- `--windowed` hides the console window
- `--name "Recipe Vault"` names it `Recipe Vault.exe`
- `--icon recipe_vault.ico` gives the `.exe` file its icon
- `--add-data "recipe_vault.ico;."` bundles a copy of the icon so the app's windows can use it too
- `--version-file version_info.txt` adds the version, description and copyright shown in the `.exe`'s **Properties > Details** tab

Close Recipe Vault before rebuilding; Windows locks a running `.exe`. When you change the version, update both `APP_VERSION` in `recipe_vault.py` and the numbers in `version_info.txt`.

The program is created in `dist\`. It makes its own `recipes.db` next to the `.exe`, so copy your existing `recipes.db` there to keep your recipes. `build\`, `dist\` and the `.spec` file aren't committed to Git. Rebuild the `.exe` after changing the code.

## Good to know
- Deleting a recipe is permanent once you click Yes. There's no undo, and `recipes.db` isn't in Git, so back it up yourself if your recipes matter.
- Recipes saved from TheMealDB keep each measure as text (like `200g` or `2 large`), and have no servings.
- Imported web recipes keep each ingredient line as written on the site (like `100g plain flour`).
- The serving scaler and grocery list read amounts like `2`, `1.5`, `1 1/2`, `1/2`, `½` and `100g`. Ranges like `2-3 cloves` and text like `to serve` are left unchanged.
- What can I make? matches whole words, so `milk` matches `300ml milk` but not `buttermilk`.
- Print uses Windows `os.startfile` behavior and sends the recipe text to the default printer.
- Some websites block apps (you'll see "error 403"). Use **From file...** for those, as described above.
- Servings must be a whole number (like `4`) and amounts a number (like `2` or `1.5`); typing letters shows a warning. Fractions like `1/2` aren't supported yet, so type `0.5`.
- If you change the table definitions (`SCHEMA`), delete `recipes.db` so it's rebuilt. `CREATE TABLE IF NOT EXISTS` skips tables that already exist, so changes don't apply to an existing database. This also deletes your saved recipes.

## Files
- `recipe_vault.py`: the app
- `recipe_vault.ico`: the app icon (used by the `.exe` and every window)
- `version_info.txt`: version details for the `.exe` (used by PyInstaller)
- `requirements.txt`: Python packages to install (`requests`, `beautifulsoup4`)
- `schema.sql`: scratch copy of the table definitions (the app uses the copy inside `recipe_vault.py`)

Copyright (c) 2026 Damien Redd. All rights reserved.
