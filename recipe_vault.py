"""
Recipe Vault
============

A desktop recipe app built with Python, tkinter and SQLite.

Features (working now):
    - Recipe list with search (by name or category)
    - Add and Edit recipes, including ingredients
    - View a recipe's details (double-click)
    - Delete a recipe (asks Yes/No first)
    - Browse Online: search TheMealDB, view a recipe and save it to the Recipe Box
    - Import from URL: paste a recipe link, or import a page saved from a browser
    - Instructions window

Features (planned):
    - What can I make?: find recipes that match the ingredients you have
    - Serving scaler and grocery list

Data is saved in recipes.db, next to this script. It is not committed to Git.
Needs two packages: pip install -r requirements.txt (requests, beautifulsoup4)

Author:  Damien Redd
GitHub:  https://github.com/Damien779/Recipe-Vault

Copyright (c) 2026 Damien Redd. All rights reserved.
"""

import json
import os
import sqlite3
import tkinter as tk
from tkinter import filedialog, messagebox

# Third-party packages (pip install -r requirements.txt)
import requests
from bs4 import BeautifulSoup

# The database always lives next to this script, wherever the app is started from
APP_DIR = os.path.dirname(os.path.abspath(__file__))
DB_FILE = os.path.join(APP_DIR, "recipes.db")

# TheMealDB's free API (the 1 is the free test key)
API_URL = "https://www.themealdb.com/api/json/v1/1/"

# Identify the app to websites (some sites block apps anyway)
HEADERS = {"User-Agent": "RecipeVault/1.0 (personal recipe app)"}

# ---------------------------------------------------------------------------
# Database schema
# ---------------------------------------------------------------------------
# One recipe has many ingredients. Each ingredient stores its recipe's id.
# Note: changing this schema doesn't update an existing database.
# Delete recipes.db to rebuild it (this deletes your recipes).

SCHEMA = """
CREATE TABLE IF NOT EXISTS recipes (
    id          INTEGER  PRIMARY KEY,
    name        TEXT     NOT NULL,
    category    TEXT,
    servings    INTEGER,
    steps       TEXT,
    source_url  TEXT,
    image_url   TEXT,
    notes       TEXT
);
CREATE TABLE IF NOT EXISTS ingredients (
    id         INTEGER  PRIMARY KEY,
    recipe_id  INTEGER  NOT NULL,
    name       TEXT     NOT NULL,
    -- Empty for "salt to taste"
    amount     REAL,
    -- Empty for counted items like "2 eggs"
    unit       TEXT,
    -- Deleting a recipe also deletes its ingredients
    FOREIGN KEY (recipe_id) REFERENCES recipes(id) ON DELETE CASCADE
);
"""


# ---------------------------------------------------------------------------
# Database functions
# ---------------------------------------------------------------------------
# PRAGMA foreign_keys = ON makes SQLite enforce the foreign key.
# ? placeholders keep user input out of the SQL (prevents SQL injection).

def init_db():
    """Create the database and tables if they don't exist yet."""
    conn = sqlite3.connect(DB_FILE)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA)
    conn.commit()
    conn.close()

def add_recipe(name, category, servings, steps, source_url=None):
    """Save a new recipe and return its id."""
    conn = sqlite3.connect(DB_FILE)
    conn.execute("PRAGMA foreign_keys = ON")
    cursor = conn.execute(
        "INSERT INTO recipes (name, category, servings, steps, source_url) VALUES (?, ?, ?, ?, ?)",
        (name, category, servings, steps, source_url)
    )
    recipe_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return recipe_id

def get_all_recipes(search_text=""):
    """Return (id, name, category) for each recipe, sorted by name.

    If search_text is given, only matching names or categories are returned.
    """
    conn = sqlite3.connect(DB_FILE)
    if search_text:
        # % on both sides means "contains"
        pattern = "%" + search_text + "%"
        cursor = conn.execute(
            "SELECT id, name, category FROM recipes "
            "WHERE name LIKE ? OR category LIKE ? "
            "ORDER BY name COLLATE NOCASE",
            (pattern, pattern)
        )
    else:
        cursor = conn.execute("SELECT id, name, category FROM recipes ORDER BY name COLLATE NOCASE")
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_recipe(recipe_id):
    """Return (name, category, servings, steps) for one recipe, or None."""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.execute(
        "SELECT name, category, servings, steps FROM recipes WHERE id = ?",
        (recipe_id,)
    )
    row = cursor.fetchone()
    conn.close()
    return row

def update_recipe(recipe_id, name, category, servings, steps):
    """Save changes to an existing recipe."""
    conn = sqlite3.connect(DB_FILE)
    conn.execute("PRAGMA foreign_keys = ON")
    # WHERE limits the change to this one recipe
    conn.execute(
        "UPDATE recipes SET name = ?, category = ?, servings = ?, steps = ? WHERE id = ?",
        (name, category, servings, steps, recipe_id)
    )
    conn.commit()
    conn.close()

def delete_recipe(recipe_id):
    """Delete a recipe and its ingredients."""
    conn = sqlite3.connect(DB_FILE)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("DELETE FROM recipes WHERE id = ?", (recipe_id,))
    conn.commit()
    conn.close()

def add_ingredient(recipe_id, name, amount, unit):
    """Add one ingredient to a recipe."""
    conn = sqlite3.connect(DB_FILE)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute(
        "INSERT INTO ingredients (recipe_id, name, amount, unit) VALUES (?, ?, ?, ?)",
        (recipe_id, name, amount, unit)
    )
    conn.commit()
    conn.close()

def get_ingredients(recipe_id):
    """Return (amount, unit, name) for each of a recipe's ingredients."""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.execute(
        "SELECT amount, unit, name FROM ingredients WHERE recipe_id = ?",
        (recipe_id,)
    )
    rows = cursor.fetchall()
    conn.close()
    return rows

def delete_ingredients(recipe_id):
    """Delete all of a recipe's ingredients."""
    conn = sqlite3.connect(DB_FILE)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("DELETE FROM ingredients WHERE recipe_id = ?", (recipe_id,))
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Online recipes (TheMealDB)
# ---------------------------------------------------------------------------

def search_online(query):
    """Search TheMealDB by name and return a list of meals (dicts)."""
    # GET .../search.php?s=<query>
    response = requests.get(API_URL + "search.php", params={"s": query}, timeout=10)
    # Stop on an HTTP error like 404
    response.raise_for_status()
    # JSON reply as a Python dict
    data = response.json()
    # "meals" is None when nothing matches
    return data["meals"] or []

def get_meal_ingredients(meal):
    """Return a meal's ingredients as a list of (measure, name) tuples."""
    ingredients = []
    # Ingredient fields are numbered 1 to 20
    for number in range(1, 21):
        name = meal.get("strIngredient" + str(number))
        measure = meal.get("strMeasure" + str(number))
        # Skip empty slots
        if not name or not name.strip():
            continue
        ingredients.append((measure.strip() if measure else "", name.strip()))
    return ingredients

def find_recipe_in(data):
    """Return the Recipe dict inside JSON-LD data, or None."""
    # Some sites wrap everything in a list
    if isinstance(data, list):
        for item in data:
            recipe = find_recipe_in(item)
            if recipe:
                return recipe
        return None
    if isinstance(data, dict):
        # "@type" can be "Recipe" or a list like ["Recipe", "NewsArticle"]
        kind = data.get("@type")
        if kind == "Recipe" or (isinstance(kind, list) and "Recipe" in kind):
            return data
        # Some sites put it inside "@graph"
        if "@graph" in data:
            return find_recipe_in(data["@graph"])
    return None

def find_recipe_data(url):
    """Download a recipe page and return its Recipe data (a dict), or None."""
    response = requests.get(url, headers=HEADERS, timeout=10)
    response.raise_for_status()
    return find_recipe_in_html(response.text)

def find_recipe_in_html(html):
    """Return the Recipe data (a dict) from a page's HTML, or None."""
    # Parse the HTML so it can be searched
    soup = BeautifulSoup(html, "html.parser")
    # Recipe data hides in <script type="application/ld+json"> tags
    for tag in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(tag.string or "")
        except json.JSONDecodeError:
            # Skip tags with broken JSON
            continue
        recipe = find_recipe_in(data)
        if recipe:
            return recipe
    # No recipe data on this page
    return None

def get_web_steps(recipe):
    """Return a web recipe's instructions as one string, one step per line."""
    instructions = recipe.get("recipeInstructions") or []
    # Some sites give one plain string
    if isinstance(instructions, str):
        return instructions.strip()
    steps = []
    for step in instructions:
        if isinstance(step, dict):
            # A HowToStep keeps its words in "text"
            steps.append(step.get("text", "").strip())
        else:
            steps.append(str(step).strip())
    # Join the steps with a line break between each
    return "\n".join(steps)

def save_web_recipe(recipe, url):
    """Save a recipe from a web page to the Recipe Box and return its id."""
    # Category can be text or a list like ["Breakfast", "Dessert"]
    category = recipe.get("recipeCategory") or ""
    if isinstance(category, list):
        category = ", ".join(category)
    new_id = add_recipe(recipe.get("name") or "Untitled recipe", category, None, get_web_steps(recipe), source_url=url)
    # Each ingredient is one line like "100g plain flour", so it all goes in name
    for line in recipe.get("recipeIngredient") or []:
        add_ingredient(new_id, line.strip(), None, None)
    return new_id

# ---------------------------------------------------------------------------
# Start the app
# ---------------------------------------------------------------------------

init_db()

# ---------------------------------------------------------------------------
# GUI (Recipe Box window)
# ---------------------------------------------------------------------------

def format_ingredient(amount, unit, ingredient_name):
    """Return an ingredient as text, like "2 cups flour"."""
    # Show 2.0 as "2"
    if amount is not None and amount.is_integer():
        amount = int(amount)
    text = str(amount or "") + " " + (unit or "") + " " + ingredient_name
    # Remove extra spaces left by an empty amount or unit
    return " ".join(text.split())

# Main window
window = tk.Tk()
window.title("Recipe Vault")
window.geometry("400x580")

# Search box
search_row = tk.Frame(window)
search_row.pack(fill="x", padx=10, pady=(10, 0))
tk.Label(search_row, text="Search:").pack(side="left")
search_entry = tk.Entry(search_row)
search_entry.pack(side="left", fill="x", expand=True, padx=(5, 0))

# Recipe list
recipe_list = tk.Listbox(window, font=("Segoe UI", 11))
recipe_list.pack(fill="both", expand=True, padx=10, pady=10)

# Database ids, in the same order as the list
recipe_ids = []

def refresh_list():
    """Reload the list from the database, using the search box."""
    recipe_list.delete(0, tk.END)
    recipe_ids.clear()
    for row in get_all_recipes(search_entry.get().strip()):
        recipe_list.insert(tk.END, row[1])
        recipe_ids.append(row[0])

def delete_selected():
    """Delete the selected recipe after asking Yes/No."""
    selection = recipe_list.curselection()
    if not selection:
        return
    index = selection[0]
    name = recipe_list.get(index)
    confirmed = messagebox.askyesno("Delete recipe", "Delete '" + name + "'? This can't be undone.")
    if not confirmed:
        return
    delete_recipe(recipe_ids[index])
    refresh_list()

def search_changed(event):
    """Filter the list as the user types."""
    refresh_list()

def edit_selected():
    """Open the form for the selected recipe."""
    selection = recipe_list.curselection()
    if not selection:
        return
    open_recipe_form(recipe_ids[selection[0]])

def view_selected(event):
    """Show the selected recipe's details in a new window."""
    selection = recipe_list.curselection()
    if not selection:
        return
    recipe_id = recipe_ids[selection[0]]
    row = get_recipe(recipe_id)
    if row is None:
        return
    name, category, servings, steps = row

    view = tk.Toplevel(window)
    view.title(name)
    tk.Label(view, text=name, font=("Segoe UI", 14, "bold")).pack(anchor="w", padx=10, pady=(10, 5))
    tk.Label(view, text="Category: " + (category or "-")).pack(anchor="w", padx=10)
    tk.Label(view, text="Servings: " + str(servings or "-")).pack(anchor="w", padx=10)

    # Ingredients
    tk.Label(view, text="Ingredients:", font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=10, pady=(10, 0))
    ingredient_rows = get_ingredients(recipe_id)
    if not ingredient_rows:
        tk.Label(view, text="-").pack(anchor="w", padx=10)
    for amount, unit, ingredient_name in ingredient_rows:
        tk.Label(view, text="• " + format_ingredient(amount, unit, ingredient_name)).pack(anchor="w", padx=20)

    # Steps
    tk.Label(view, text="Steps:", font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=10, pady=(10, 0))
    tk.Label(view, text=steps or "-", wraplength=350, justify="left").pack(anchor="w", padx=10, pady=(0, 10))

def open_recipe_form(recipe_id=None):
    """Open the recipe form: empty to add, filled in to edit."""
    form = tk.Toplevel(window)
    form.title("Add Recipe" if recipe_id is None else "Edit Recipe")

    # Name (required)
    tk.Label(form, text="Name").pack(anchor="w", padx=10, pady=(10, 0))
    name_entry = tk.Entry(form, width=40)
    name_entry.pack(padx=10)

    # Category
    tk.Label(form, text="Category").pack(anchor="w", padx=10, pady=(10, 0))
    category_entry = tk.Entry(form, width=40)
    category_entry.pack(padx=10)

    # Servings
    tk.Label(form, text="Servings").pack(anchor="w", padx=10, pady=(10, 0))
    servings_entry = tk.Entry(form, width=40)
    servings_entry.pack(padx=10)

    # Steps
    tk.Label(form, text="Steps").pack(anchor="w", padx=10, pady=(10, 0))
    steps_text = tk.Text(form, width=40, height=8)
    steps_text.pack(padx=10)

    # Ingredient boxes on one row: amount, unit, name
    tk.Label(form, text="Ingredients (amount, unit, name)").pack(anchor="w", padx=10, pady=(10, 0))
    ingredient_row = tk.Frame(form)
    ingredient_row.pack(fill="x", padx=10)
    amount_entry = tk.Entry(ingredient_row, width=6)
    amount_entry.pack(side="left")
    unit_entry = tk.Entry(ingredient_row, width=8)
    unit_entry.pack(side="left", padx=(5, 0))
    ingredient_name_entry = tk.Entry(ingredient_row, width=18)
    ingredient_name_entry.pack(side="left", padx=(5, 0))

    # Ingredients in the form; saved to the database on Save
    ingredients = []
    ingredient_list = tk.Listbox(form, height=5)
    ingredient_list.pack(fill="x", padx=10, pady=(5, 0))

    def add_ingredient_row():
        """Add the typed ingredient to the form's list."""
        ingredient_name = ingredient_name_entry.get().strip()
        if not ingredient_name:
            return
        amount_text = amount_entry.get().strip()
        try:
            amount = float(amount_text) if amount_text else None
        except ValueError:
            messagebox.showwarning("Invalid amount", "Amount must be a number, like 2 or 1.5.", parent=form)
            return
        unit = unit_entry.get().strip() or None
        ingredients.append((amount, unit, ingredient_name))
        ingredient_list.insert(tk.END, format_ingredient(amount, unit, ingredient_name))
        # Clear the boxes for the next one
        amount_entry.delete(0, tk.END)
        unit_entry.delete(0, tk.END)
        ingredient_name_entry.delete(0, tk.END)

    tk.Button(ingredient_row, text="Add", command=add_ingredient_row).pack(side="left", padx=(5, 0))

    def remove_ingredient_row():
        """Remove the selected ingredient from the form's list."""
        selection = ingredient_list.curselection()
        if not selection:
            return
        index = selection[0]
        ingredient_list.delete(index)
        ingredients.pop(index)

    tk.Button(form, text="Remove selected ingredient", command=remove_ingredient_row).pack(anchor="w", padx=10, pady=(5, 0))

    # When editing, fill in the recipe's current values
    if recipe_id is not None:
        row = get_recipe(recipe_id)
        if row is None:
            form.destroy()
            return
        name, category, servings, steps = row
        name_entry.insert(0, name)
        category_entry.insert(0, category or "")
        servings_entry.insert(0, "" if servings is None else str(servings))
        steps_text.insert("1.0", steps or "")
        for amount, unit, ingredient_name in get_ingredients(recipe_id):
            ingredients.append((amount, unit, ingredient_name))
            ingredient_list.insert(tk.END, format_ingredient(amount, unit, ingredient_name))

    def save():
        """Save the recipe and its ingredients, then close the form."""
        name = name_entry.get().strip()
        if not name:
            messagebox.showwarning("Missing name", "Please enter a recipe name.", parent=form)
            return
        category = category_entry.get().strip()
        servings_text = servings_entry.get().strip()
        try:
            servings = int(servings_text) if servings_text else None
        except ValueError:
            messagebox.showwarning("Invalid servings", "Servings must be a whole number, like 4.", parent=form)
            return
        steps = steps_text.get("1.0", tk.END).strip()

        if recipe_id is None:
            # New recipe: save it first to get its id
            saved_id = add_recipe(name, category, servings, steps)
        else:
            # Existing recipe: update it and replace its ingredients
            update_recipe(recipe_id, name, category, servings, steps)
            delete_ingredients(recipe_id)
            saved_id = recipe_id
        for amount, unit, ingredient_name in ingredients:
            add_ingredient(saved_id, ingredient_name, amount, unit)
        refresh_list()
        form.destroy()

    tk.Button(form, text="Save", command=save).pack(pady=10)

def open_browse_window():
    """Search TheMealDB, view results and save them to the Recipe Box."""
    browse = tk.Toplevel(window)
    browse.title("Browse Online")
    browse.geometry("400x450")

    # Search row
    query_row = tk.Frame(browse)
    query_row.pack(fill="x", padx=10, pady=(10, 0))
    query_entry = tk.Entry(query_row)
    query_entry.pack(side="left", fill="x", expand=True)

    # Results list, with each meal's dict kept in the same order
    results_list = tk.Listbox(browse, font=("Segoe UI", 11))
    results_list.pack(fill="both", expand=True, padx=10, pady=10)
    results = []

    def run_search():
        """Search online and fill the results list."""
        query = query_entry.get().strip()
        if not query:
            return
        # No internet or a timeout
        try:
            meals = search_online(query)
        except requests.RequestException:
            messagebox.showerror("Network error", "Couldn't reach TheMealDB. Check your internet connection.", parent=browse)
            return
        results_list.delete(0, tk.END)
        results.clear()
        for meal in meals:
            results_list.insert(tk.END, meal["strMeal"])
            results.append(meal)
        if not meals:
            messagebox.showinfo("No results", "No recipes found for '" + query + "'.", parent=browse)

    def search_on_enter(event):
        """Pressing Enter searches too."""
        run_search()

    def view_result(event):
        """Show the selected online recipe's details."""
        selection = results_list.curselection()
        if not selection:
            return
        # Meal dict at the same position as the selected name
        meal = results[selection[0]]

        details = tk.Toplevel(browse)
        details.title(meal["strMeal"])
        tk.Label(details, text=meal["strMeal"], font=("Segoe UI", 14, "bold")).pack(anchor="w", padx=10, pady=(10, 5))
        tk.Label(details, text="Category: " + (meal.get("strCategory") or "-")).pack(anchor="w", padx=10)

        # Ingredients
        tk.Label(details, text="Ingredients:", font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=10, pady=(10, 0))
        for measure, name in get_meal_ingredients(meal):
            tk.Label(details, text="• " + (measure + " " + name).strip()).pack(anchor="w", padx=20)

        # Instructions (a Text box, since they can be long)
        tk.Label(details, text="Instructions:", font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=10, pady=(10, 0))
        instructions = tk.Text(details, width=60, height=12, wrap="word")
        instructions.insert("1.0", meal.get("strInstructions") or "-")
        # Read-only
        instructions.config(state="disabled")
        instructions.pack(padx=10, pady=(0, 10))

        def save_to_box():
            """Save this online recipe to the Recipe Box."""
            # TheMealDB has no servings
            new_id = add_recipe(meal["strMeal"], meal.get("strCategory") or "", None, meal.get("strInstructions") or "")
            for measure, name in get_meal_ingredients(meal):
                # Measures are free text like "2 large", so they go in unit
                add_ingredient(new_id, name, None, measure or None)
            # Show it in the main list
            refresh_list()
            messagebox.showinfo("Saved", "'" + meal["strMeal"] + "' was saved to your Recipe Box.", parent=details)

        tk.Button(details, text="Save to Recipe Box", command=save_to_box).pack(pady=(0, 10))

    # Search with the button or Enter; double-click a result to view it
    tk.Button(query_row, text="Search", command=run_search).pack(side="left", padx=(5, 0))
    query_entry.bind("<Return>", search_on_enter)
    results_list.bind("<Double-Button-1>", view_result)

def open_import_window():
    """Paste a recipe link and import it into the Recipe Box."""
    importer = tk.Toplevel(window)
    importer.title("Import from URL")

    tk.Label(importer, text="Recipe link:").pack(anchor="w", padx=10, pady=(10, 0))
    url_entry = tk.Entry(importer, width=60)
    url_entry.pack(padx=10)

    def import_recipe():
        """Download the page, find the recipe and save it."""
        url = url_entry.get().strip()
        if not url:
            return
        # A link must start with http:// or https://
        if not url.startswith(("http://", "https://")):
            messagebox.showwarning("Invalid link", "Paste a full link starting with http:// or https://", parent=importer)
            return
        try:
            recipe = find_recipe_data(url)
        # The site answered with an error code, like 403 Forbidden
        except requests.HTTPError as error:
            messagebox.showerror("Couldn't open page", "The website returned error " + str(error.response.status_code) + ". Some sites block apps like this one.", parent=importer)
            return
        # No internet, timeout, or the site doesn't exist
        except requests.RequestException:
            messagebox.showerror("Network error", "Couldn't reach that website. Check the link and your internet connection.", parent=importer)
            return
        # The page loaded but has no recipe data
        if recipe is None:
            messagebox.showinfo("No recipe found", "This page doesn't have recipe data the app can read.", parent=importer)
            return
        save_web_recipe(recipe, url)
        refresh_list()
        messagebox.showinfo("Imported", "'" + (recipe.get("name") or "Recipe") + "' was added to your Recipe Box.", parent=importer)
        # Clear the box for the next link
        url_entry.delete(0, tk.END)

    def import_on_enter(event):
        """Pressing Enter imports too."""
        import_recipe()

    def import_from_file():
        """Import a recipe page saved from a browser (Ctrl+S)."""
        path = filedialog.askopenfilename(
            parent=importer,
            title="Choose a saved recipe page",
            filetypes=[("Web pages", "*.html *.htm"), ("All files", "*.*")]
        )
        # Cancel returns an empty string
        if not path:
            return
        try:
            with open(path, encoding="utf-8", errors="replace") as file:
                html = file.read()
        except OSError:
            messagebox.showerror("Couldn't open file", "That file couldn't be read.", parent=importer)
            return
        recipe = find_recipe_in_html(html)
        if recipe is None:
            messagebox.showinfo("No recipe found", "That page doesn't have recipe data the app can read.", parent=importer)
            return
        # Most recipe data includes the page's own link
        save_web_recipe(recipe, recipe.get("url"))
        refresh_list()
        messagebox.showinfo("Imported", "'" + (recipe.get("name") or "Recipe") + "' was added to your Recipe Box.", parent=importer)

    # Add (from the link) and From file buttons on one row
    button_row = tk.Frame(importer)
    button_row.pack(pady=10)
    tk.Button(button_row, text="Add", command=import_recipe).pack(side="left")
    tk.Button(button_row, text="From file...", command=import_from_file).pack(side="left", padx=(5, 0))
    url_entry.bind("<Return>", import_on_enter)

    # Tip for sites that block the app
    tk.Label(importer, text="Site blocked? Open the recipe in your browser, press Ctrl+S to save it\nas \"Webpage, HTML only\", then click From file...", justify="left", fg="gray30").pack(anchor="w", padx=10, pady=(0, 10))

# Help text for the Instructions window
HELP_TEXT = """RECIPE BOX
- Add Recipe: fill in the name (required), category, servings and steps.
  Add ingredients one at a time (amount, unit, name) and click Add.
  Click Save when you're done.
- View: double-click a recipe in the list.
- Edit: select a recipe and click Edit. Change anything, then Save.
  To remove an ingredient, select it and click Remove selected ingredient.
- Delete: select a recipe and click Delete. It asks Yes/No first.
  Deleting can't be undone.
- Search: type in the Search box at the top to filter by name or category.

BROWSE ONLINE (TheMealDB)
- Type a recipe name and press Enter or click Search.
- Double-click a result to see its ingredients and instructions.
- Click Save to Recipe Box to copy it into your recipes.

IMPORT FROM URL
- Find a recipe in your web browser and copy its link from the address bar.
- Paste it into the Recipe link box and click Add (or press Enter).
- Works with most recipe sites that include standard recipe data,
  like BBC Good Food.

IMPORT FROM A SAVED PAGE
Some sites (like AllRecipes) block apps from downloading their pages.
For those:
1. Open the recipe in Chrome or Edge.
2. Press Ctrl+S.
3. Choose "Webpage, HTML only" and save it anywhere.
4. In Import from URL, click From file... and pick the saved file.

GOOD TO KNOW
- Your recipes are saved in recipes.db, next to the app.
- Amounts must be numbers like 2 or 1.5 (type 0.5, not 1/2).
- Imported recipes keep each ingredient as written on the site,
  like "100g plain flour".
- Browse Online and Import from URL need an internet connection.
"""

def open_instructions():
    """Show how to use the app."""
    help_window = tk.Toplevel(window)
    help_window.title("Instructions")
    # Scrollbar next to a read-only Text box
    scrollbar = tk.Scrollbar(help_window)
    scrollbar.pack(side="right", fill="y")
    help_text = tk.Text(help_window, width=70, height=30, wrap="word", yscrollcommand=scrollbar.set)
    help_text.insert("1.0", HELP_TEXT)
    help_text.config(state="disabled")
    help_text.pack(side="left", fill="both", expand=True, padx=(10, 0), pady=10)
    scrollbar.config(command=help_text.yview)

# Double-click a recipe to view it; typing in the search box filters the list
recipe_list.bind("<Double-Button-1>", view_selected)
search_entry.bind("<KeyRelease>", search_changed)

# Buttons
add_button = tk.Button(window, text="Add Recipe", command=open_recipe_form)
add_button.pack(pady=(0, 5))

edit_button = tk.Button(window, text="Edit", command=edit_selected)
edit_button.pack(pady=(0, 5))

browse_button = tk.Button(window, text="Browse Online", command=open_browse_window)
browse_button.pack(pady=(0, 5))

import_button = tk.Button(window, text="Import from URL", command=open_import_window)
import_button.pack(pady=(0, 5))

delete_button = tk.Button(window, text="Delete", command=delete_selected)
delete_button.pack(pady=(0, 5))

instructions_button = tk.Button(window, text="Instructions", command=open_instructions)
instructions_button.pack(pady=(0, 10))

refresh_list()
window.mainloop()
