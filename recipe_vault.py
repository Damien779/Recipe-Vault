"""
Recipe Vault
============

A desktop recipe app built with Python, tkinter and SQLite.

Features (working now):
    - Recipe list: shows every saved recipe
    - Add Recipe: a form for name, category, servings, steps and ingredients
      (amount, unit, name); letters in number boxes show a warning
    - View: double-click a recipe to see its category, servings,
      ingredients and steps
    - Edit: change a recipe and add or remove its ingredients
    - Search: filter the list by name or category as you type
    - Delete: asks Yes/No first, then removes the selected recipe and its
      ingredients

Features (planned):
    - What can I make?: find recipes that match the ingredients you have
    - Browse Online: search TheMealDB and save recipes to your Recipe Box
    - Import from URL: pull a recipe from a public recipe web page
    - Serving scaler and grocery list

How it stores data:
    Everything is saved in a SQLite database file, recipes.db, in the same
    folder as this script, no matter which folder the app is started from.
    The file is created automatically the first time the app runs. It holds
    your own recipes, so it is not committed to Git.

Author:  Damien Redd
GitHub:  https://github.com/Damien779/Recipe-Vault

Copyright (c) 2026 Damien Redd. All rights reserved.
"""

# Built-in module for working with file paths
import os
# Built-in module for working with SQLite databases
import sqlite3
# Built-in module for building the GUI (windows, buttons, lists)
import tkinter as tk
# Pop-up message boxes (warnings, yes/no questions)
from tkinter import messagebox

# Folder this script is in, so the database is always saved next to it.
# __file__ is this script's path; abspath makes it a full path, and dirname
# strips the file name, leaving just the folder. (A plain "recipes.db" would
# be relative to the current working directory, which changes depending on
# where the app is started from.)
APP_DIR = os.path.dirname(os.path.abspath(__file__))
# Full path to the database file
DB_FILE = os.path.join(APP_DIR, "recipes.db")

# ---------------------------------------------------------------------------
# Database schema
# ---------------------------------------------------------------------------
# The SQL that creates the two tables. It runs every time the app starts,
# but "IF NOT EXISTS" means existing tables (and your recipes) are left alone.
#
# NOTE: because of "IF NOT EXISTS", editing this schema does NOT change a
# table that already exists. After a schema change, delete recipes.db so it
# is rebuilt (this deletes your saved recipes), or write a migration.
#
# Relationship: one recipe has many ingredients (one-to-many). Each
# ingredient row stores the id of its recipe in recipe_id (a foreign key).

SCHEMA = """
CREATE TABLE IF NOT EXISTS recipes (
    -- Unique id, auto-assigned by SQLite
    id          INTEGER  PRIMARY KEY,
    -- Required: every recipe needs a name
    name        TEXT     NOT NULL,
    category    TEXT,
    -- Whole number of servings
    servings    INTEGER,
    steps       TEXT,
    source_url  TEXT,
    -- Web address of a photo
    image_url   TEXT,
    -- Last column: no comma after it
    notes       TEXT
);
CREATE TABLE IF NOT EXISTS ingredients (
    -- Unique id, auto-assigned
    id         INTEGER  PRIMARY KEY,
    -- Every ingredient belongs to a recipe
    recipe_id  INTEGER  NOT NULL,
    name       TEXT     NOT NULL,
    -- Decimal (1.5); empty for "salt to taste"
    amount     REAL,
    -- Empty for counted items ("2 eggs")
    unit       TEXT,
    -- Deleting a recipe deletes its ingredients
    FOREIGN KEY (recipe_id) REFERENCES recipes(id) ON DELETE CASCADE
);
"""


# ---------------------------------------------------------------------------
# Database functions
# ---------------------------------------------------------------------------
# Each function opens its own connection, does one job, and closes it.
# "PRAGMA foreign_keys = ON" is needed on every connection that changes data,
# because SQLite does not enforce foreign keys unless it is turned on.
# Values are always passed with ? placeholders, never pasted into the SQL
# string, which protects against SQL injection.

def init_db():
    """Create recipes.db and its tables if they don't exist yet."""
    # Open the database file, or create it if it doesn't exist
    conn = sqlite3.connect(DB_FILE)
    conn.execute("PRAGMA foreign_keys = ON")
    # Run both CREATE TABLE statements
    conn.executescript(SCHEMA)
    # Save changes
    conn.commit()
    conn.close()

def add_recipe(name, category, servings, steps):
    """Save a new recipe and return its new id."""
    conn = sqlite3.connect(DB_FILE)
    conn.execute("PRAGMA foreign_keys = ON")
    # 4 columns and 4 placeholders, then 4 values in the same order
    cursor = conn.execute(
        "INSERT INTO recipes (name, category, servings, steps) VALUES (?, ?, ?, ?)",
        (name, category, servings, steps)
    )
    # The id SQLite just assigned to the new row
    recipe_id = cursor.lastrowid
    # Save changes
    conn.commit()
    conn.close()
    return recipe_id

def get_all_recipes(search_text=""):
    """Return recipes as (id, name, category) tuples, sorted by name.

    If search_text is given, only recipes whose name or category contains it
    are returned. search_text="" is a default value, so calling
    get_all_recipes() with no argument still returns every recipe.
    """
    conn = sqlite3.connect(DB_FILE)
    # Read only, so no commit is needed
    if search_text:
        # LIKE with a % wildcard on both sides means "contains". SQLite's LIKE
        # ignores upper/lower case for English letters.
        pattern = "%" + search_text + "%"
        # Implicit string concatenation: the three strings below join into one
        # SQL statement. The same pattern fills both ? placeholders.
        cursor = conn.execute(
            "SELECT id, name, category FROM recipes "
            "WHERE name LIKE ? OR category LIKE ? "
            "ORDER BY name COLLATE NOCASE",
            (pattern, pattern)
        )
    else:
        # ORDER BY sorts by name; COLLATE NOCASE ignores upper/lower case
        cursor = conn.execute("SELECT id, name, category FROM recipes ORDER BY name COLLATE NOCASE")
    # List of tuples, one per row
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_recipe(recipe_id):
    """Return one recipe as a (name, category, servings, steps) tuple, or None if not found."""
    conn = sqlite3.connect(DB_FILE)
    # Only the recipe whose id matches
    cursor = conn.execute(
        "SELECT name, category, servings, steps FROM recipes WHERE id = ?",
        (recipe_id,)
    )
    # An id is unique, so there's at most one row: fetch just that one
    row = cursor.fetchone()
    conn.close()
    return row

def update_recipe(recipe_id, name, category, servings, steps):
    """Save changes to an existing recipe."""
    conn = sqlite3.connect(DB_FILE)
    conn.execute("PRAGMA foreign_keys = ON")
    # SET lists the columns to change; WHERE picks the one recipe to change.
    # Without WHERE, UPDATE would overwrite every recipe.
    conn.execute(
        "UPDATE recipes SET name = ?, category = ?, servings = ?, steps = ? WHERE id = ?",
        (name, category, servings, steps, recipe_id)
    )
    # Save changes
    conn.commit()
    conn.close()

def delete_recipe(recipe_id):
    """Delete one recipe. Its ingredients are removed too (ON DELETE CASCADE)."""
    conn = sqlite3.connect(DB_FILE)
    # Needed for the cascade to work
    conn.execute("PRAGMA foreign_keys = ON")
    # The comma in (recipe_id,) makes a one-item tuple
    conn.execute("DELETE FROM recipes WHERE id = ?", (recipe_id,))
    # Save changes
    conn.commit()
    conn.close()

def add_ingredient(recipe_id, name, amount, unit):
    """Add one ingredient to a recipe. Use None for an empty amount or unit."""
    conn = sqlite3.connect(DB_FILE)
    # Rejects a recipe_id that doesn't exist
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute(
        "INSERT INTO ingredients (recipe_id, name, amount, unit) VALUES (?, ?, ?, ?)",
        (recipe_id, name, amount, unit)
    )
    conn.commit()
    conn.close()

def get_ingredients(recipe_id):
    """Return one recipe's ingredients as a list of (amount, unit, name) tuples."""
    conn = sqlite3.connect(DB_FILE)
    # SQL column name in the string, Python value in the tuple
    cursor = conn.execute(
        "SELECT amount, unit, name FROM ingredients WHERE recipe_id = ?",
        (recipe_id,)
    )
    rows = cursor.fetchall()
    conn.close()
    return rows

def delete_ingredients(recipe_id):
    """Remove all of one recipe's ingredients (Edit re-saves them from the form)."""
    conn = sqlite3.connect(DB_FILE)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("DELETE FROM ingredients WHERE recipe_id = ?", (recipe_id,))
    # Save changes
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Start the app
# ---------------------------------------------------------------------------

# Make sure the database and tables exist (next to this script)
init_db()

# ---------------------------------------------------------------------------
# GUI (Recipe Box window)
# ---------------------------------------------------------------------------

def format_ingredient(amount, unit, ingredient_name):
    """Return one ingredient as display text, e.g. "2 cups flour"."""
    # Show 2.0 as "2" but keep 1.5 as "1.5". is_integer() is a float
    # method that is True when there's nothing after the decimal point.
    if amount is not None and amount.is_integer():
        amount = int(amount)
    # Build the line; "or" skips an empty amount or unit
    text = str(amount or "") + " " + (unit or "") + " " + ingredient_name
    # An empty amount or unit leaves extra spaces ("1  egg"). split() breaks
    # the text into words, dropping all the spaces, and " ".join() puts the
    # words back together with exactly one space between them.
    return " ".join(text.split())

# Main window
window = tk.Tk()
window.title("Recipe Vault")
window.geometry("400x500")

# Search row above the list: a label and a box on one line
search_row = tk.Frame(window)
search_row.pack(fill="x", padx=10, pady=(10, 0))
tk.Label(search_row, text="Search:").pack(side="left")
search_entry = tk.Entry(search_row)
# fill="x" with expand=True stretches the box across the rest of the row
search_entry.pack(side="left", fill="x", expand=True, padx=(5, 0))

# List of recipe names; stretches to fill the window when resized
recipe_list = tk.Listbox(window, font=("Segoe UI", 11))
recipe_list.pack(fill="both", expand=True, padx=10, pady=10)

# Ids that match the Listbox rows, in the same order
recipe_ids = []

def refresh_list():
    """Reload the recipe names from the database into the Listbox.

    Only recipes matching the search box are shown (all of them when it's empty).
    """
    # Clear the Listbox first so recipes aren't listed twice
    recipe_list.delete(0, tk.END)
    # Clear the id list too, so it stays in sync with the Listbox
    recipe_ids.clear()
    # Whatever is typed in the search box filters the list
    for row in get_all_recipes(search_entry.get().strip()):
        # row is (id, name, category); show the name
        recipe_list.insert(tk.END, row[1])
        # Remember this row's id at the same position
        recipe_ids.append(row[0])

def delete_selected():
    """Ask for confirmation, delete the selected recipe, then refresh the list."""
    # Positions of the selected rows, as a tuple like (1,)
    selection = recipe_list.curselection()
    # Guard clause: curselection() returns an empty tuple () when nothing is
    # selected, which is falsy, so return exits the function early
    if not selection:
        return
    index = selection[0]
    # The name shown in that row, so the question can include it
    name = recipe_list.get(index)
    # Ask first, because deleting can't be undone. askyesno returns True for
    # Yes and False for No. Single quotes inside the double-quoted string put
    # the name in quotes without ending the string early.
    confirmed = messagebox.askyesno("Delete recipe", "Delete '" + name + "'? This can't be undone.")
    # Guard clause: stop here if they clicked No. This must come BEFORE
    # delete_recipe(), and it must check confirmed (the answer), not selection
    if not confirmed:
        return
    # Look up the id at the same position and delete that recipe
    delete_recipe(recipe_ids[index])
    # Rebuild the list so it matches the database
    refresh_list()

# Called by .bind() on every key press in the search box. Like view_selected,
# it needs the event parameter because .bind() always passes one.
def search_changed(event):
    """Re-filter the list as the user types in the search box."""
    refresh_list()

def edit_selected():
    """Open the recipe form filled in with the selected recipe."""
    selection = recipe_list.curselection()
    # Guard clause: nothing selected
    if not selection:
        return
    # Look up the database id at the same position as the Listbox row
    open_recipe_form(recipe_ids[selection[0]])

# Called by .bind(), which always passes an event object (which widget,
# mouse position, etc.), so it needs the event parameter even though it's unused
def view_selected(event):
    """Open a window showing the selected recipe's details and ingredients."""
    # Which row was double-clicked
    selection = recipe_list.curselection()
    # Guard clause: double-clicking empty space selects nothing
    if not selection:
        return
    # Look up the database id at the same position as the Listbox row
    recipe_id = recipe_ids[selection[0]]
    # One tuple (name, category, servings, steps), or None
    row = get_recipe(recipe_id)
    # Guard clause: the recipe may not exist anymore
    if row is None:
        return
    # Tuple unpacking: split the 4-item tuple into 4 variables at once
    name, category, servings, steps = row

    # Details window
    view = tk.Toplevel(window)
    view.title(name)
    # Recipe name as a bold heading
    tk.Label(view, text=name, font=("Segoe UI", 14, "bold")).pack(anchor="w", padx=10, pady=(10, 5))
    # "or" shows "-" when the value is empty or None
    tk.Label(view, text="Category: " + (category or "-")).pack(anchor="w", padx=10)
    # str() turns the number into text so it can be joined with +
    tk.Label(view, text="Servings: " + str(servings or "-")).pack(anchor="w", padx=10)
    # "Ingredients:" heading
    tk.Label(view, text="Ingredients:", font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=10, pady=(10, 0))
    # List of (amount, unit, name) tuples for this recipe; [] if it has none
    ingredient_rows = get_ingredients(recipe_id)
    # Show "-" when the recipe has no ingredients (an empty list is falsy)
    if not ingredient_rows:
        tk.Label(view, text="-").pack(anchor="w", padx=10)
    for amount, unit, ingredient_name in ingredient_rows:
        # Bullet in front; padx=20 indents the ingredients under their heading
        tk.Label(view, text="• " + format_ingredient(amount, unit, ingredient_name)).pack(anchor="w", padx=20)
    # "Steps:" heading
    tk.Label(view, text="Steps:", font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=10, pady=(10, 0))
    # wraplength wraps long text; justify keeps wrapped lines left-aligned
    tk.Label(view, text=steps or "-", wraplength=350, justify="left").pack(anchor="w", padx=10, pady=(0, 10))

# recipe_id=None is a default parameter: the Add button calls
# open_recipe_form() with no argument (a new recipe), and Edit passes the id
# of the recipe to change.
def open_recipe_form(recipe_id=None):
    """Open the recipe form: empty for a new recipe, filled in for editing."""
    # Second window on top of the main one
    form = tk.Toplevel(window)
    # Conditional expression picks the window title
    form.title("Add Recipe" if recipe_id is None else "Edit Recipe")

    # Name (required)
    tk.Label(form, text="Name").pack(anchor="w", padx=10, pady=(10, 0))
    name_entry = tk.Entry(form, width=40)
    name_entry.pack(padx=10)

    # Category
    tk.Label(form, text="Category").pack(anchor="w", padx=10, pady=(10, 0))
    category_entry = tk.Entry(form, width=40)
    category_entry.pack(padx=10)

    # Servings (whole number)
    tk.Label(form, text="Servings").pack(anchor="w", padx=10, pady=(10, 0))
    servings_entry = tk.Entry(form, width=40)
    servings_entry.pack(padx=10)

    # Steps (multi-line, so a Text widget instead of an Entry)
    tk.Label(form, text="Steps").pack(anchor="w", padx=10, pady=(10, 0))
    steps_text = tk.Text(form, width=40, height=8)
    steps_text.pack(padx=10)

    # Ingredients heading
    tk.Label(form, text="Ingredients (amount, unit, name)").pack(anchor="w", padx=10, pady=(10, 0))
    # A Frame groups widgets so they can sit side by side on one row
    ingredient_row = tk.Frame(form)
    ingredient_row.pack(fill="x", padx=10)
    # side="left" packs each widget to the right of the previous one
    amount_entry = tk.Entry(ingredient_row, width=6)
    amount_entry.pack(side="left")
    unit_entry = tk.Entry(ingredient_row, width=8)
    unit_entry.pack(side="left", padx=(5, 0))
    ingredient_name_entry = tk.Entry(ingredient_row, width=18)
    ingredient_name_entry.pack(side="left", padx=(5, 0))

    # Ingredients added so far, as (amount, unit, name) tuples. They are
    # only saved to the database when Save is clicked.
    ingredients = []
    # Shows the ingredients added so far
    ingredient_list = tk.Listbox(form, height=5)
    ingredient_list.pack(fill="x", padx=10, pady=(5, 0))

    def add_ingredient_row():
        """Add the typed ingredient to the form's list, then clear the boxes."""
        ingredient_name = ingredient_name_entry.get().strip()
        # Guard clause: an ingredient needs a name
        if not ingredient_name:
            return
        amount_text = amount_entry.get().strip()
        # Decimal number (like 1.5), or None if the box is empty.
        # try/except catches letters like "two" instead of crashing.
        try:
            amount = float(amount_text) if amount_text else None
        except ValueError:
            messagebox.showwarning("Invalid amount", "Amount must be a number, like 2 or 1.5.", parent=form)
            return
        # "or None" turns an empty string into None
        unit = unit_entry.get().strip() or None
        # Remember it for when Save is clicked
        ingredients.append((amount, unit, ingredient_name))
        # Show it in the form's list, e.g. "2 cups flour"
        ingredient_list.insert(tk.END, format_ingredient(amount, unit, ingredient_name))
        # Clear the boxes for the next ingredient
        amount_entry.delete(0, tk.END)
        unit_entry.delete(0, tk.END)
        ingredient_name_entry.delete(0, tk.END)

    # Add button at the end of the ingredient row
    tk.Button(ingredient_row, text="Add", command=add_ingredient_row).pack(side="left", padx=(5, 0))

    def remove_ingredient_row():
        """Remove the ingredient selected in the form's list."""
        selection = ingredient_list.curselection()
        # Guard clause: nothing selected
        if not selection:
            return
        index = selection[0]
        # Remove it from both lists at the same position, so they stay in
        # sync (the same idea as recipe_list and recipe_ids)
        ingredient_list.delete(index)
        ingredients.pop(index)

    # Remove button under the form's ingredient list
    tk.Button(form, text="Remove selected ingredient", command=remove_ingredient_row).pack(anchor="w", padx=10, pady=(5, 0))

    # Editing: fill the form with the recipe's current values
    if recipe_id is not None:
        row = get_recipe(recipe_id)
        # Guard clause: the recipe may have been deleted
        if row is None:
            form.destroy()
            return
        name, category, servings, steps = row
        # insert(0, ...) puts text at the start of an Entry
        name_entry.insert(0, name)
        category_entry.insert(0, category or "")
        # An Entry holds text, so the number becomes a string ("" if empty)
        servings_entry.insert(0, "" if servings is None else str(servings))
        # A Text widget uses "1.0" (line 1, character 0) as its start
        steps_text.insert("1.0", steps or "")
        # Load the existing ingredients into the form's list
        for amount, unit, ingredient_name in get_ingredients(recipe_id):
            ingredients.append((amount, unit, ingredient_name))
            ingredient_list.insert(tk.END, format_ingredient(amount, unit, ingredient_name))

    # Nested function: save() can use the form's widgets (name_entry, etc.)
    # because they are local variables of open_recipe_form() (a closure)
    def save():
        """Read the form, add or update the recipe and its ingredients, refresh the list, close the form."""
        # Read the name and trim extra spaces
        name = name_entry.get().strip()
        # Guard clause: a recipe must have a name (NOT NULL)
        if not name:
            messagebox.showwarning("Missing name", "Please enter a recipe name.", parent=form)
            return
        # Category is optional; an empty box saves as an empty string
        category = category_entry.get().strip()
        servings_text = servings_entry.get().strip()
        # Whole number, or None if the box is empty.
        # try/except catches letters like "four" instead of crashing.
        try:
            servings = int(servings_text) if servings_text else None
        except ValueError:
            messagebox.showwarning("Invalid servings", "Servings must be a whole number, like 4.", parent=form)
            return
        # A Text widget needs a start and end position
        steps = steps_text.get("1.0", tk.END).strip()
        if recipe_id is None:
            # Adding: save the recipe first and keep its new id. The
            # ingredients need it, and the foreign key only accepts an
            # existing recipe. (A new name, saved_id, is used because assigning
            # to recipe_id here would make it a separate local variable.)
            saved_id = add_recipe(name, category, servings, steps)
        else:
            # Editing: overwrite the recipe, then remove its old ingredients so
            # the form's list (with any additions or removals) replaces them
            update_recipe(recipe_id, name, category, servings, steps)
            delete_ingredients(recipe_id)
            saved_id = recipe_id
        # Tuple unpacking in a for loop: each item is (amount, unit, name)
        for amount, unit, ingredient_name in ingredients:
            add_ingredient(saved_id, ingredient_name, amount, unit)
        # Show the change in the main list
        refresh_list()
        # Close the form window
        form.destroy()

    # Save button at the bottom of the form
    tk.Button(form, text="Save", command=save).pack(pady=10)

# Double-clicking a recipe opens its details. "<Double-Button-1>" means a
# double-click with mouse button 1 (the left button)
recipe_list.bind("<Double-Button-1>", view_selected)
# Every key released in the search box re-filters the list
search_entry.bind("<KeyRelease>", search_changed)

# Buttons under the list (packed in this order: Add, Edit, then Delete)
# Opens an empty recipe form (no argument, so recipe_id is None)
add_button = tk.Button(window, text="Add Recipe", command=open_recipe_form)
add_button.pack(pady=(0, 5))

# Opens the form filled in with the selected recipe
edit_button = tk.Button(window, text="Edit", command=edit_selected)
edit_button.pack(pady=(0, 5))

# Deletes the selected recipe
delete_button = tk.Button(window, text="Delete", command=delete_selected)
delete_button.pack(pady=(0, 10))

# Fill the list when the app starts
refresh_list()
# Start the event loop: keeps the window open and responding
window.mainloop()
