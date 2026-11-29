"""
Recipe Vault
============

A desktop recipe app built with Python, tkinter and SQLite.

Features (working now):
    - Recipe list with search (by name or category)
    - Farmhouse-themed ttk controls and consistent window layouts
    - Add and Edit recipes, including ingredients
    - View a recipe's details (double-click)
    - Delete a recipe (asks Yes/No first)
    - Browse Online: search TheMealDB, view a recipe and save it to the Recipe Box
    - Import from URL: paste a recipe link, or import a page saved from a browser
    - What can I make?: rank recipes by how few ingredients you're missing
    - Serving scaler in the recipe details window
    - Grocery List: combine several recipes' ingredients into one list
    - Print a recipe (with the current servings) from the details window
    - Long recipe windows scroll instead of growing past the screen
    - Packaged as a Windows .exe with PyInstaller (with version details)
    - Instructions window
    - About window (version, author, GitHub link)
    - Custom icon on the .exe and every window

Features (planned):
    - Favorites

Data is saved in recipes.db beside the script or packaged executable. It is not committed to Git.
Printing uses the Windows default printer.
Needs two packages: pip install -r requirements.txt (requests, beautifulsoup4)

Author:  Damien Redd
GitHub:  https://github.com/Damien779/Recipe-Vault

Copyright (c) 2026 Damien Redd. All rights reserved.
"""

import json
import os
import re
import sqlite3
import sys
import tempfile
import tkinter as tk
import webbrowser
from tkinter import filedialog, messagebox, ttk

# Third-party packages (pip install -r requirements.txt)
import requests
from bs4 import BeautifulSoup

# The database lives next to the script, or next to the .exe when packaged
if getattr(sys, "frozen", False):
    APP_DIR = os.path.dirname(sys.executable)
else:
    APP_DIR = os.path.dirname(os.path.abspath(__file__))
DB_FILE = os.path.join(APP_DIR, "recipes.db")

# Files bundled into the .exe are unpacked to a temp folder (sys._MEIPASS)
RESOURCE_DIR = getattr(sys, "_MEIPASS", APP_DIR)
ICON_FILE = os.path.join(RESOURCE_DIR, "recipe_vault.ico")

# App details for the About window (keep in step with version_info.txt)
APP_NAME = "Recipe Vault"
APP_VERSION = "1.0.0"
APP_AUTHOR = "Damien Redd"
GITHUB_URL = "https://github.com/Damien779/Recipe-Vault"
COPYRIGHT = "Copyright (c) 2026 Damien Redd. All rights reserved."

# TheMealDB's free API (the 1 is the free test key)
API_URL = "https://www.themealdb.com/api/json/v1/1/"

# Identify the app to websites (some sites block apps anyway)
HEADERS = {"User-Agent": "RecipeVault/1.0 (personal recipe app)"}

# Farmhouse kitchen colors
BG_COLOR = "#FBF6EE"
PANEL_COLOR = "#E9DCC9"
ACCENT_COLOR = "#C8553D"
TEXT_COLOR = "#3E2C23"
FIELD_COLOR = "#FFFFFF"
# Darker shades for buttons under the mouse, and muted text for tips
PANEL_HOVER = "#DCCAB0"
ACCENT_HOVER = "#A8432F"
MUTED_COLOR = "#7A6555"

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

def get_all_ingredients():
    """Return (recipe_id, recipe_name, ingredient_name) for every ingredient."""
    conn = sqlite3.connect(DB_FILE)
    # JOIN matches each ingredient to its recipe through recipe_id
    cursor = conn.execute(
        "SELECT recipes.id, recipes.name, ingredients.name "
        "FROM recipes JOIN ingredients ON ingredients.recipe_id = recipes.id"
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
# Ingredient helpers (scaling, matching, grocery lists)
# ---------------------------------------------------------------------------

# Fraction characters some recipe sites use
UNICODE_FRACTIONS = {"½": 0.5, "¼": 0.25, "¾": 0.75, "⅓": 1 / 3, "⅔": 2 / 3, "⅛": 0.125}

# A number at the start of text: "1 1/2", "1/2", "1.5", "2", "1½" or "½"
QUANTITY_PATTERN = re.compile(r"^\s*(\d+(?:\.\d+)?\s+\d+/\d+|\d+/\d+|\d+(?:\.\d+)?(?:\s*[½¼¾⅓⅔⅛])?|[½¼¾⅓⅔⅛])")

# Words that don't change what an ingredient is ("a pinch of salt")
FILLER_WORDS = {"a", "an", "and", "of", "to", "taste", "pinch", "freshly", "ground", "black",
                "sea", "kosher", "table", "cold", "warm", "hot", "for", "seasoning", "some"}

# Ingredients most kitchens always have
STAPLE_WORDS = {"salt", "pepper", "water"}

# Measurement words, so "300ml milk" can be split into 300, "ml", "milk"
UNIT_WORDS = {"g", "gram", "grams", "kg", "mg", "ml", "l", "litre", "litres", "liter", "liters",
              "tsp", "teaspoon", "teaspoons", "tbsp", "tablespoon", "tablespoons", "cup", "cups",
              "oz", "ounce", "ounces", "lb", "lbs", "pound", "pounds", "pinch", "pinches",
              "clove", "cloves", "can", "cans", "tin", "tins", "slice", "slices", "stick", "sticks"}


def quantity_value(text):
    """Turn quantity text like "1 1/2" or "1½" into a number, or None."""
    for character, value in UNICODE_FRACTIONS.items():
        text = text.replace(character, " " + str(value))
    total = 0
    for part in text.split():
        if "/" in part:
            top, bottom = part.split("/")
            if float(bottom) == 0:
                return None
            total += float(top) / float(bottom)
        else:
            total += float(part)
    return total

def parse_quantity(text):
    """Split "2 large eggs" into (2.0, " large eggs"), or return (None, text)."""
    if not text:
        return None, text
    match = QUANTITY_PATTERN.match(text)
    if not match:
        return None, text
    rest = text[match.end():]
    # Ranges like "2-3 cloves" or "2 to 3 cloves" are left alone
    if re.match(r"\s*(-|–|to\s)\s*\d", rest):
        return None, text
    return quantity_value(match.group(1)), rest

def format_amount(value):
    """Return a number as friendly text: 2, "1 1/2", "1/3" or 2.25."""
    whole = int(value)
    fraction = value - whole
    if fraction < 0.01:
        return str(whole)
    if fraction > 0.99:
        return str(whole + 1)
    for amount, text in ((0.125, "1/8"), (0.25, "1/4"), (1 / 3, "1/3"), (0.5, "1/2"), (2 / 3, "2/3"), (0.75, "3/4")):
        if abs(fraction - amount) < 0.01:
            return text if whole == 0 else str(whole) + " " + text
    return ("%.2f" % value).rstrip("0").rstrip(".")

def scale_ingredient(amount, unit, ingredient_name, factor):
    """Return an ingredient as text with its amount multiplied by factor."""
    if factor == 1:
        return format_ingredient(amount, unit, ingredient_name)
    # Typed-in recipes store the amount as a number
    if amount is not None:
        return " ".join((format_amount(amount * factor) + " " + (unit or "") + " " + ingredient_name).split())
    # TheMealDB recipes keep the measure text in unit, like "200g"
    if unit:
        value, rest = parse_quantity(unit)
        if value is None:
            return format_ingredient(None, unit, ingredient_name)
        return " ".join((format_amount(value * factor) + rest + " " + ingredient_name).split())
    # Web recipes keep the whole line in the name, like "100g plain flour"
    value, rest = parse_quantity(ingredient_name)
    if value is None:
        return ingredient_name
    return format_amount(value * factor) + rest

def split_ingredient(amount, unit, ingredient_name):
    """Return (amount, unit, item) for any ingredient, with amount as a number or None."""
    if amount is not None:
        return amount, unit or "", ingredient_name
    if unit:
        value, rest = parse_quantity(unit)
        if value is None:
            return None, unit, ingredient_name
        return value, rest.strip(), ingredient_name
    value, rest = parse_quantity(ingredient_name)
    if value is None:
        return None, "", ingredient_name
    # Split off a unit word if there is one, like "ml" in "300ml milk"
    words = rest.split()
    if len(words) > 1 and words[0].lower().rstrip(".") in UNIT_WORDS:
        return value, words[0], " ".join(words[1:])
    return value, "", rest.strip()

def ingredient_words(text):
    """Return the set of lowercase words in text."""
    return set(re.findall(r"[a-z]+", text.lower()))

def word_forms(word):
    """Return a word with and without plural endings, so "egg" matches "eggs"."""
    forms = {word, word + "s", word + "es"}
    if word.endswith("es"):
        forms.add(word[:-2])
    if word.endswith("s"):
        forms.add(word[:-1])
    return forms

def is_staple(ingredient_name):
    """True for salt, pepper or water (like "a pinch of salt")."""
    words = ingredient_words(ingredient_name) - FILLER_WORDS
    return bool(words) and words <= STAPLE_WORDS

def has_ingredient(ingredient_name, have_terms):
    """True if any of the terms (like "eggs" or "plain flour") is in the ingredient."""
    words = ingredient_words(ingredient_name)
    for term in have_terms:
        # Every word of the term must appear, in any plural form
        if all(word_forms(term_word) & words for term_word in term.split()):
            return True
    return False

def recipes_you_can_make(have_text, ignore_staples):
    """Rank recipes by how few ingredients are missing.

    Returns a list of (recipe_id, recipe_name, missing) where missing is a
    list of ingredient names. Recipes that use none of the ingredients are left out.
    """
    have_terms = [term.strip().lower() for term in have_text.split(",") if term.strip()]
    # Group every ingredient by recipe: {recipe_id: (name, [ingredient names])}
    recipes = {}
    for recipe_id, recipe_name, ingredient_name in get_all_ingredients():
        if recipe_id not in recipes:
            recipes[recipe_id] = (recipe_name, [])
        recipes[recipe_id][1].append(ingredient_name)

    results = []
    for recipe_id, (recipe_name, ingredient_names) in recipes.items():
        needed = [name for name in ingredient_names if not (ignore_staples and is_staple(name))]
        missing = [name for name in needed if not has_ingredient(name, have_terms)]
        # Skip recipes that use none of the ingredients
        if len(missing) == len(needed):
            continue
        results.append((recipe_id, recipe_name, missing))
    # Fewest missing first, then alphabetical
    results.sort(key=lambda result: (len(result[2]), result[1].lower()))
    return results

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
window.title(APP_NAME)
window.configure(bg=BG_COLOR)
window.minsize(400, 500)
# Open in the middle of the screen
x = (window.winfo_screenwidth() - 400) // 2
y = (window.winfo_screenheight() - 600) // 2
window.geometry("400x600+" + str(x) + "+" + str(y))
# default= gives every window the icon; skip it if the file is missing
try:
    window.iconbitmap(default=ICON_FILE)
except tk.TclError:
    pass

# Classic tk widgets (Listbox, Text, and the windows themselves) get their
# colors from option_add; it must run before those widgets are created
window.option_add("*Toplevel.background", BG_COLOR)
window.option_add("*Listbox.background", FIELD_COLOR)
window.option_add("*Listbox.foreground", TEXT_COLOR)
window.option_add("*Listbox.selectBackground", ACCENT_COLOR)
window.option_add("*Listbox.selectForeground", "white")
window.option_add("*Listbox.relief", "flat")
window.option_add("*Listbox.highlightThickness", 1)
window.option_add("*Listbox.highlightColor", ACCENT_COLOR)
window.option_add("*Listbox.highlightBackground", PANEL_COLOR)
window.option_add("*Text.background", FIELD_COLOR)
window.option_add("*Text.foreground", TEXT_COLOR)
window.option_add("*Text.insertBackground", TEXT_COLOR)
window.option_add("*Text.selectBackground", ACCENT_COLOR)
window.option_add("*Text.selectForeground", "white")
window.option_add("*Text.relief", "flat")
window.option_add("*Text.highlightThickness", 1)
window.option_add("*Text.highlightColor", ACCENT_COLOR)
window.option_add("*Text.highlightBackground", PANEL_COLOR)

# Use one ttk Style object for the app's themed widgets
style = ttk.Style()
style.theme_use("alt")
# "." is the root style: every ttk widget starts from it
style.configure(".", background=BG_COLOR, foreground=TEXT_COLOR)
# Buttons: same size and font, beige by default
style.configure("TButton", width=18, font=("Segoe UI", 10), padding=(6, 4), background=PANEL_COLOR, foreground=TEXT_COLOR)
# Main-action buttons: bold and tomato red
style.configure("Bold.TButton", font=("Segoe UI", 10, "bold"), background=ACCENT_COLOR, foreground="white")
# map() sets colors for states: "active" is under the mouse, "pressed" is clicked
style.map("TButton", background=[("pressed", PANEL_HOVER), ("active", PANEL_HOVER)])
style.map("Bold.TButton", background=[("pressed", ACCENT_HOVER), ("active", ACCENT_HOVER)], foreground=[("active", "white")])
# Labels match the buttons' font
style.configure("TLabel", font=("Segoe UI", 10))
# Text boxes: white inside, with a little padding
style.configure("TEntry", padding=4, fieldbackground=FIELD_COLOR, foreground=TEXT_COLOR, insertcolor=TEXT_COLOR)
style.configure("TSpinbox", fieldbackground=FIELD_COLOR, foreground=TEXT_COLOR, background=PANEL_COLOR, arrowcolor=TEXT_COLOR)
# Keep the checkbox from turning grey under the mouse
style.configure("TCheckbutton", indicatorbackground=FIELD_COLOR)
style.map("TCheckbutton", background=[("active", BG_COLOR)])
# Scrollbars: beige bar on a cream track
style.configure("Vertical.TScrollbar", background=PANEL_COLOR, troughcolor=BG_COLOR, arrowcolor=TEXT_COLOR)
style.map("Vertical.TScrollbar", background=[("active", PANEL_HOVER)])
# Bold section headings
style.configure("Heading.TLabel", font=("Segoe UI", 10, "bold"))
# Big bold recipe names, in the accent color
style.configure("Title.TLabel", font=("Segoe UI", 14, "bold"), foreground=ACCENT_COLOR)
# Small muted tips
style.configure("Tip.TLabel", foreground=MUTED_COLOR)

# Search box
search_row = ttk.Frame(window)
search_row.pack(fill="x", padx=10, pady=(10, 0))
ttk.Label(search_row, text="Search:").pack(side="left")
search_entry = ttk.Entry(search_row)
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
    show_recipe(recipe_ids[selection[0]])

def place_window(win, width=None, height=None):
    """Center a new window over the main window, optionally at a fixed size."""
    # Hide it while it's measured, so it doesn't flash in the corner
    win.withdraw()
    win.update()
    fixed_size = width is not None
    width = width or win.winfo_reqwidth()
    height = height or win.winfo_reqheight()
    x = window.winfo_rootx() + (window.winfo_width() - width) // 2
    y = window.winfo_rooty() + (window.winfo_height() - height) // 2
    # Keep the whole window on the screen
    x = max(0, min(x, win.winfo_screenwidth() - width))
    y = max(0, min(y, win.winfo_screenheight() - height - 80))
    if fixed_size:
        win.geometry(str(width) + "x" + str(height) + "+" + str(x) + "+" + str(y))
    else:
        win.geometry("+" + str(x) + "+" + str(y))
    win.deiconify()

def make_scrollable(parent):
    """Return a frame inside parent that scrolls when it's taller than the screen."""
    # Leave room for the taskbar and title bar
    max_height = parent.winfo_screenheight() - 200
    # A Canvas can scroll; the Scrollbar moves it
    canvas = tk.Canvas(parent, bg=BG_COLOR, highlightthickness=0)
    scrollbar = ttk.Scrollbar(parent, orient="vertical", command=canvas.yview)
    canvas.configure(yscrollcommand=scrollbar.set)
    scrollbar.pack(side="right", fill="y")
    canvas.pack(side="left", fill="both", expand=True)
    # The frame that holds the content sits inside the canvas
    body = ttk.Frame(canvas)
    canvas.create_window((0, 0), window=body, anchor="nw")

    def update_scroll_area(event):
        """Fit the canvas to the frame, up to max_height."""
        canvas.configure(scrollregion=canvas.bbox("all"), width=body.winfo_reqwidth(), height=min(body.winfo_reqheight(), max_height))

    # Run it whenever the frame changes size
    body.bind("<Configure>", update_scroll_area)

    def scroll_wheel(event):
        """Scroll with the mouse wheel."""
        # Text boxes scroll themselves
        if isinstance(event.widget, tk.Text):
            return
        canvas.yview_scroll(int(-event.delta / 120), "units")

    parent.bind("<MouseWheel>", scroll_wheel)
    return body

def show_recipe(recipe_id):
    """Show a recipe's details, with a serving scaler, in a new window."""
    row = get_recipe(recipe_id)
    if row is None:
        return
    name, category, servings, steps = row

    view = tk.Toplevel(window)
    view.title(name)
    # Everything goes in a scrollable frame
    body = make_scrollable(view)
    ttk.Label(body, text=name, style="Title.TLabel").pack(anchor="w", padx=10, pady=(10, 5))
    ttk.Label(body, text="Category: " + (category or "-")).pack(anchor="w", padx=10)

    # Serving scaler: servings if the recipe has them, otherwise batches
    base = servings or 1
    scale_row = ttk.Frame(body)
    scale_row.pack(anchor="w", padx=10, pady=(5, 0))
    ttk.Label(scale_row, text="Servings:" if servings else "Batches:").pack(side="left")
    scale_value = tk.StringVar()
    if servings:
        scale_box = ttk.Spinbox(scale_row, from_=1, to=99, increment=1, width=5, textvariable=scale_value)
    else:
        scale_box = ttk.Spinbox(scale_row, values=("0.5", "1", "1.5", "2", "3", "4"), width=5, textvariable=scale_value)
    scale_box.pack(side="left", padx=(5, 0))
    scale_value.set(str(base))

    # Ingredients, with their labels kept so the scaler can update them
    ttk.Label(body, text="Ingredients:", style="Heading.TLabel").pack(anchor="w", padx=10, pady=(10, 0))
    ingredient_labels = []
    ingredient_rows = get_ingredients(recipe_id)
    if not ingredient_rows:
        ttk.Label(body, text="-").pack(anchor="w", padx=10)
    for amount, unit, ingredient_name in ingredient_rows:
        label = ttk.Label(body, text="• " + format_ingredient(amount, unit, ingredient_name))
        label.pack(anchor="w", padx=20)
        ingredient_labels.append((label, amount, unit, ingredient_name))

    def update_amounts(*args):
        """Rescale every ingredient when the servings box changes."""
        try:
            factor = float(scale_value.get()) / base
        except ValueError:
            return
        if factor <= 0:
            return
        for label, amount, unit, ingredient_name in ingredient_labels:
            label.config(text="• " + scale_ingredient(amount, unit, ingredient_name, factor))

    # Run update_amounts whenever the servings value changes
    scale_value.trace_add("write", update_amounts)

    # Steps
    ttk.Label(body, text="Steps:", style="Heading.TLabel").pack(anchor="w", padx=10, pady=(10, 0))
    ttk.Label(body, text=steps or "-", wraplength=350, justify="left").pack(anchor="w", padx=10, pady=(0, 10))

    def print_recipe():
        """Print the recipe, with the current servings, on the default printer."""
        lines = [name, "", "Category: " + (category or "-")]
        lines.append(("Servings: " if servings else "Batches: ") + scale_value.get())
        lines += ["", "Ingredients:"]
        lines += [label.cget("text") for label, amount, unit, ingredient_name in ingredient_labels] or ["-"]
        lines += ["", "Steps:", steps or "-"]
        # Save it as a text file in the temp folder; characters Windows
        # doesn't allow in file names are removed
        safe_name = re.sub(r'[\\/:*?"<>|]', "", name)
        path = os.path.join(tempfile.gettempdir(), "Recipe Vault - " + safe_name + ".txt")
        try:
            with open(path, "w", encoding="utf-8") as file:
                file.write("\n".join(lines) + "\n")
            # Windows sends the file to the default printer (through Notepad)
            os.startfile(path, "print")
        except (OSError, AttributeError):
            messagebox.showerror("Couldn't print", "The recipe couldn't be sent to the printer.", parent=view)

    ttk.Button(body, text="Print", width=10, command=print_recipe).pack(pady=(0, 10))
    place_window(view)

def open_recipe_form(recipe_id=None):
    """Open the recipe form: empty to add, filled in to edit."""
    form = tk.Toplevel(window)
    form.title("Add Recipe" if recipe_id is None else "Edit Recipe")

    # Name (required)
    ttk.Label(form, text="Name").pack(anchor="w", padx=10, pady=(10, 0))
    name_entry = ttk.Entry(form, width=40)
    name_entry.pack(padx=10)

    # Category
    ttk.Label(form, text="Category").pack(anchor="w", padx=10, pady=(10, 0))
    category_entry = ttk.Entry(form, width=40)
    category_entry.pack(padx=10)

    # Servings
    ttk.Label(form, text="Servings").pack(anchor="w", padx=10, pady=(10, 0))
    servings_entry = ttk.Entry(form, width=40)
    servings_entry.pack(padx=10)

    # Steps
    ttk.Label(form, text="Steps").pack(anchor="w", padx=10, pady=(10, 0))
    steps_text = tk.Text(form, width=40, height=8)
    steps_text.pack(padx=10)

    # Ingredient boxes on one row: amount, unit, name
    ttk.Label(form, text="Ingredients (amount, unit, name)", style="Heading.TLabel").pack(anchor="w", padx=10, pady=(10, 0))
    ingredient_row = ttk.Frame(form)
    ingredient_row.pack(fill="x", padx=10)
    amount_entry = ttk.Entry(ingredient_row, width=6)
    amount_entry.pack(side="left")
    unit_entry = ttk.Entry(ingredient_row, width=8)
    unit_entry.pack(side="left", padx=(5, 0))
    ingredient_name_entry = ttk.Entry(ingredient_row, width=18)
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

    ttk.Button(ingredient_row, text="Add", width=6, command=add_ingredient_row).pack(side="left", padx=(5, 0))

    def remove_ingredient_row():
        """Remove the selected ingredient from the form's list."""
        selection = ingredient_list.curselection()
        if not selection:
            return
        index = selection[0]
        ingredient_list.delete(index)
        ingredients.pop(index)

    ttk.Button(form, text="Remove selected ingredient", width=26, command=remove_ingredient_row).pack(anchor="w", padx=10, pady=(5, 0))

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

    ttk.Button(form, text="Save", style="Bold.TButton", command=save).pack(pady=10)
    place_window(form)

def open_browse_window():
    """Search TheMealDB, view results and save them to the Recipe Box."""
    browse = tk.Toplevel(window)
    browse.title("Browse Online")

    # Search row
    query_row = ttk.Frame(browse)
    query_row.pack(fill="x", padx=10, pady=(10, 0))
    query_entry = ttk.Entry(query_row)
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
        # Everything goes in a scrollable frame
        body = make_scrollable(details)
        ttk.Label(body, text=meal["strMeal"], style="Title.TLabel").pack(anchor="w", padx=10, pady=(10, 5))
        ttk.Label(body, text="Category: " + (meal.get("strCategory") or "-")).pack(anchor="w", padx=10)

        # Ingredients
        ttk.Label(body, text="Ingredients:", style="Heading.TLabel").pack(anchor="w", padx=10, pady=(10, 0))
        for measure, name in get_meal_ingredients(meal):
            ttk.Label(body, text="• " + (measure + " " + name).strip()).pack(anchor="w", padx=20)

        # Instructions (a Text box, since they can be long)
        ttk.Label(body, text="Instructions:", style="Heading.TLabel").pack(anchor="w", padx=10, pady=(10, 0))
        instructions = tk.Text(body, width=60, height=12, wrap="word")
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

        ttk.Button(body, text="Save to Recipe Box", style="Bold.TButton", width=20, command=save_to_box).pack(pady=(0, 10))
        place_window(details)

    # Search with the button or Enter; double-click a result to view it
    ttk.Button(query_row, text="Search", width=8, command=run_search).pack(side="left", padx=(5, 0))
    query_entry.bind("<Return>", search_on_enter)
    results_list.bind("<Double-Button-1>", view_result)
    place_window(browse, 450, 500)

def open_import_window():
    """Paste a recipe link and import it into the Recipe Box."""
    importer = tk.Toplevel(window)
    importer.title("Import from URL")

    ttk.Label(importer, text="Recipe link:").pack(anchor="w", padx=10, pady=(10, 0))
    url_entry = ttk.Entry(importer, width=60)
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
    button_row = ttk.Frame(importer)
    button_row.pack(pady=10)
    ttk.Button(button_row, text="Add", style="Bold.TButton", width=8, command=import_recipe).pack(side="left")
    ttk.Button(button_row, text="From file...", width=12, command=import_from_file).pack(side="left", padx=(5, 0))
    url_entry.bind("<Return>", import_on_enter)

    # Tip for sites that block the app
    ttk.Label(importer, text="Site blocked? Open the recipe in your browser, press Ctrl+S to save it\nas \"Webpage, HTML only\", then click From file...", justify="left", style="Tip.TLabel").pack(anchor="w", padx=10, pady=(0, 10))
    place_window(importer)

def open_make_window():
    """Find recipes you can make with the ingredients you have."""
    maker = tk.Toplevel(window)
    maker.title("What can I make?")

    ttk.Label(maker, text="Ingredients you have (separate with commas):").pack(anchor="w", padx=10, pady=(10, 0))
    have_row = ttk.Frame(maker)
    have_row.pack(fill="x", padx=10)
    have_entry = ttk.Entry(have_row)
    have_entry.pack(side="left", fill="x", expand=True)

    ignore_staples = tk.BooleanVar(value=True)
    ttk.Checkbutton(maker, text="Don't count salt, pepper and water", variable=ignore_staples).pack(anchor="w", padx=10)

    # Results, with recipe ids kept in the same order
    results_list = tk.Listbox(maker, font=("Segoe UI", 11))
    results_list.pack(fill="both", expand=True, padx=10, pady=10)
    result_ids = []

    def find_recipes():
        """Rank recipes by how few ingredients are missing."""
        have_text = have_entry.get().strip()
        if not have_text:
            return
        results_list.delete(0, tk.END)
        result_ids.clear()
        for recipe_id, recipe_name, missing in recipes_you_can_make(have_text, ignore_staples.get()):
            if not missing:
                text = recipe_name + "  —  ready to make!"
            else:
                # Show up to 3 missing ingredients, without their amounts or units
                names = [split_ingredient(None, None, name)[2][:25] for name in missing[:3]]
                more = ", ..." if len(missing) > 3 else ""
                text = recipe_name + "  —  missing " + str(len(missing)) + ": " + ", ".join(names) + more
            results_list.insert(tk.END, text)
            result_ids.append(recipe_id)
        if not result_ids:
            messagebox.showinfo("No matches", "None of your recipes use those ingredients.", parent=maker)

    def find_on_enter(event):
        """Pressing Enter searches too."""
        find_recipes()

    def open_result(event):
        """Show the double-clicked recipe."""
        selection = results_list.curselection()
        if selection:
            show_recipe(result_ids[selection[0]])

    # Find with the button or Enter; double-click a result to view it
    ttk.Button(have_row, text="Find recipes", width=12, command=find_recipes).pack(side="left", padx=(5, 0))
    have_entry.bind("<Return>", find_on_enter)
    results_list.bind("<Double-Button-1>", open_result)
    place_window(maker, 450, 500)

def open_grocery_window():
    """Combine the ingredients of several recipes into one shopping list."""
    grocery = tk.Toplevel(window)
    grocery.title("Grocery List")

    ttk.Label(grocery, text="Select recipes (click each one you want):").pack(anchor="w", padx=10, pady=(10, 0))
    # selectmode="multiple" lets you pick more than one; exportselection=False
    # keeps the selection when you click somewhere else
    pick_list = tk.Listbox(grocery, selectmode="multiple", exportselection=False, height=8, width=50)
    pick_list.pack(fill="x", padx=10)
    pick_ids = []
    for recipe_id, recipe_name, category in get_all_recipes():
        pick_list.insert(tk.END, recipe_name)
        pick_ids.append(recipe_id)

    # The finished list (read-only, with a scrollbar)
    list_row = ttk.Frame(grocery)
    list_row.pack(fill="both", expand=True, padx=10, pady=(10, 0))
    scrollbar = ttk.Scrollbar(list_row)
    scrollbar.pack(side="right", fill="y")
    list_text = tk.Text(list_row, width=50, height=15, wrap="word", state="disabled", yscrollcommand=scrollbar.set)
    list_text.pack(side="left", fill="both", expand=True)
    scrollbar.config(command=list_text.yview)

    def make_list():
        """Combine the selected recipes' ingredients, adding up matching ones."""
        selection = pick_list.curselection()
        if not selection:
            messagebox.showinfo("No recipes", "Select at least one recipe first.", parent=grocery)
            return
        # {(unit, item, has no amount): [amount, unit, item]}
        combined = {}
        for index in selection:
            for amount, unit, ingredient_name in get_ingredients(pick_ids[index]):
                amount, unit, item = split_ingredient(amount, unit, ingredient_name)
                key = (unit.lower(), item.lower(), amount is None)
                if key in combined:
                    # Same ingredient and unit: add the amounts together
                    if amount is not None:
                        combined[key][0] += amount
                else:
                    combined[key] = [amount, unit, item]

        lines = []
        for amount, unit, item in sorted(combined.values(), key=lambda entry: entry[2].lower()):
            if amount is not None:
                lines.append("• " + " ".join((format_amount(amount) + " " + unit + " " + item).split()))
            elif unit:
                lines.append("• " + item + " (" + unit + ")")
            else:
                lines.append("• " + item)
        names = [pick_list.get(index) for index in selection]
        text = "Grocery list for: " + ", ".join(names) + "\n\n" + "\n".join(lines)

        # Text boxes must be enabled to change them, then disabled again
        list_text.config(state="normal")
        list_text.delete("1.0", tk.END)
        list_text.insert("1.0", text)
        list_text.config(state="disabled")

    def copy_list():
        """Copy the grocery list to the clipboard."""
        text = list_text.get("1.0", tk.END).strip()
        if not text:
            return
        grocery.clipboard_clear()
        grocery.clipboard_append(text)
        messagebox.showinfo("Copied", "The grocery list was copied. Paste it anywhere with Ctrl+V.", parent=grocery)

    def save_list():
        """Save the grocery list as a text file."""
        text = list_text.get("1.0", tk.END).strip()
        if not text:
            return
        path = filedialog.asksaveasfilename(
            parent=grocery,
            title="Save grocery list",
            defaultextension=".txt",
            initialfile="grocery list.txt",
            filetypes=[("Text files", "*.txt")]
        )
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as file:
                file.write(text + "\n")
        except OSError:
            messagebox.showerror("Couldn't save", "The file couldn't be saved there.", parent=grocery)

    # Make, Copy and Save buttons on one row
    button_row = ttk.Frame(grocery)
    button_row.pack(pady=10)
    ttk.Button(button_row, text="Make list", style="Bold.TButton", width=10, command=make_list).pack(side="left")
    ttk.Button(button_row, text="Copy", width=8, command=copy_list).pack(side="left", padx=(5, 0))
    ttk.Button(button_row, text="Save as...", width=10, command=save_list).pack(side="left", padx=(5, 0))
    place_window(grocery)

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

WHAT CAN I MAKE?
- Type the ingredients you have, separated by commas (like: eggs, flour, milk)
  and press Enter or click Find recipes.
- Recipes are listed with the fewest missing ingredients first.
- Leave "Don't count salt, pepper and water" ticked to ignore those.
- Double-click a result to open it.

SERVING SCALER
- Open a recipe (double-click it) and change the Servings box.
  Every amount updates to match.
- Recipes without servings show Batches instead (0.5 = half, 2 = double).
- Amounts that aren't numbers, like "to serve", stay the same.
- Long recipes scroll: use the scrollbar or the mouse wheel.

PRINTING
- Open a recipe and click Print. It prints on your default printer
  with the servings currently shown.

GROCERY LIST
- Click Grocery List, then click each recipe you want (click again to unselect).
- Click Make list. Matching ingredients are added together.
- Click Copy to paste the list somewhere else, or Save as... for a text file.

IMPORT FROM A SAVED PAGE
Some sites (like AllRecipes) block apps from downloading their pages.
For those:
1. Open the recipe in Chrome or Edge.
2. Press Ctrl+S.
3. Choose "Webpage, HTML only" and save it anywhere.
4. In Import from URL, click From file... and pick the saved file.

GOOD TO KNOW
- Click About to see the version and a link to the project on GitHub.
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
    scrollbar = ttk.Scrollbar(help_window)
    scrollbar.pack(side="right", fill="y")
    help_text = tk.Text(help_window, width=70, height=30, wrap="word", yscrollcommand=scrollbar.set)
    help_text.insert("1.0", HELP_TEXT)
    help_text.config(state="disabled")
    help_text.pack(side="left", fill="both", expand=True, padx=(10, 0), pady=10)
    scrollbar.config(command=help_text.yview)
    place_window(help_window)

def open_about():
    """Show the app's version, author and GitHub link."""
    about = tk.Toplevel(window)
    about.title("About " + APP_NAME)
    about.resizable(False, False)
    ttk.Label(about, text=APP_NAME, style="Title.TLabel").pack(padx=40, pady=(20, 0))
    ttk.Label(about, text="Version " + APP_VERSION).pack()
    ttk.Label(about, text="Your recipe box, with online recipes and grocery lists.", style="Tip.TLabel").pack(padx=20, pady=(5, 15))
    ttk.Label(about, text="Made by " + APP_AUTHOR).pack()

    def open_github(event):
        """Open the GitHub page in the web browser."""
        webbrowser.open(GITHUB_URL)

    # A label that works like a link
    link = ttk.Label(about, text=GITHUB_URL, foreground=ACCENT_COLOR, cursor="hand2")
    link.pack()
    link.bind("<Button-1>", open_github)
    ttk.Label(about, text=COPYRIGHT, style="Tip.TLabel").pack(padx=20, pady=(15, 0))
    ttk.Button(about, text="Close", width=10, command=about.destroy).pack(pady=(10, 20))
    place_window(about)

# Double-click a recipe to view it; typing in the search box filters the list
recipe_list.bind("<Double-Button-1>", view_selected)
search_entry.bind("<KeyRelease>", search_changed)

# Buttons in two columns: (text, command, style)
button_grid = ttk.Frame(window)
button_grid.pack(pady=(0, 10))
buttons = [
    ("Add Recipe", open_recipe_form, "Bold.TButton"),
    ("Edit", edit_selected, "TButton"),
    ("Delete", delete_selected, "TButton"),
    ("Grocery List", open_grocery_window, "TButton"),
    ("Browse Online", open_browse_window, "TButton"),
    ("Import from URL", open_import_window, "TButton"),
    ("What can I make?", open_make_window, "TButton"),
    ("Instructions", open_instructions, "TButton"),
]
# enumerate counts 0, 1, 2...: // 2 gives the row, % 2 the column
for number, (text, command, style_name) in enumerate(buttons):
    ttk.Button(button_grid, text=text, command=command, style=style_name).grid(row=number // 2, column=number % 2, padx=4, pady=4)
# About sits alone on the last row, centered across both columns
ttk.Button(button_grid, text="About", command=open_about).grid(row=len(buttons) // 2, column=0, columnspan=2, pady=4)

refresh_list()
window.mainloop()
