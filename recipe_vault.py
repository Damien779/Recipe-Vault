"""
Recipe Vault
============

A desktop recipe app built with Python, tkinter and SQLite.

Features (planned):
    - Recipe Box: save, view, edit, delete and search your own recipes
    - What can I make?: find recipes that match the ingredients you have
    - Browse Online: search TheMealDB and save recipes to your Recipe Box
    - Import from URL: pull a recipe from a public recipe web page
    - Serving scaler and grocery list

How it stores data:
    Everything is saved in a SQLite database file, recipes.db, in the same
    folder as this script. The file is created automatically the first time
    the app runs. It holds your own recipes, so it is not committed to Git.

Author:  Damien Redd
GitHub:  https://github.com/Damien779/Recipe-Vault

Copyright (c) 2026 Damien Redd. All rights reserved.
"""

# Built-in module for working with SQLite databases
import sqlite3
# Built-in module for building the GUI (windows, buttons, lists)
import tkinter as tk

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
    conn = sqlite3.connect("recipes.db")
    conn.execute("PRAGMA foreign_keys = ON")
    # Run both CREATE TABLE statements
    conn.executescript(SCHEMA)
    # Save changes
    conn.commit()
    conn.close()

def add_recipe(name, category, servings, steps):
    """Save a new recipe and return its new id."""
    conn = sqlite3.connect("recipes.db")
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

def get_all_recipes():
    """Return every recipe as a list of (id, name, category) tuples."""
    conn = sqlite3.connect("recipes.db")
    # Read only, so no commit is needed
    cursor = conn.execute("SELECT id, name, category FROM recipes")
    # List of tuples, one per row
    rows = cursor.fetchall()
    conn.close()
    return rows

def delete_recipe(recipe_id):
    """Delete one recipe. Its ingredients are removed too (ON DELETE CASCADE)."""
    conn = sqlite3.connect("recipes.db")
    # Needed for the cascade to work
    conn.execute("PRAGMA foreign_keys = ON")
    # The comma in (recipe_id,) makes a one-item tuple
    conn.execute("DELETE FROM recipes WHERE id = ?", (recipe_id,))
    # Save changes
    conn.commit()
    conn.close()

def add_ingredient(recipe_id, name, amount, unit):
    """Add one ingredient to a recipe. Use None for an empty amount or unit."""
    conn = sqlite3.connect("recipes.db")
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
    conn = sqlite3.connect("recipes.db")
    # SQL column name in the string, Python value in the tuple
    cursor = conn.execute(
        "SELECT amount, unit, name FROM ingredients WHERE recipe_id = ?",
        (recipe_id,)
    )
    rows = cursor.fetchall()
    conn.close()
    return rows


# ---------------------------------------------------------------------------
# Start the app
# ---------------------------------------------------------------------------

# Make sure the database and tables exist
init_db()

# Test recipes: run once to add them, then keep these commented out
#add_recipe("Pancakes", "Breakfast", 4, "Mix, then cook.")
#add_recipe("Chili", "Dinner", 6, "Brown beef, add beans, simmer.")

# ---------------------------------------------------------------------------
# GUI (Recipe Box window)
# ---------------------------------------------------------------------------

# Main window
window = tk.Tk()
window.title("Recipe Vault")
window.geometry("400x500")

# List of recipe names; stretches to fill the window when resized
recipe_list = tk.Listbox(window, font=("Segoe UI", 11))
recipe_list.pack(fill="both", expand=True, padx=10, pady=10)

# Ids that match the Listbox rows, in the same order
recipe_ids = []

def refresh_list():
    """Reload the recipe names from the database into the Listbox."""
    # Clear the Listbox first so recipes aren't listed twice
    recipe_list.delete(0, tk.END)
    # Clear the id list too, so it stays in sync with the Listbox
    recipe_ids.clear()
    for row in get_all_recipes():
        # row is (id, name, category); show the name
        recipe_list.insert(tk.END, row[1])
        # Remember this row's id at the same position
        recipe_ids.append(row[0])

def delete_selected():
    """Delete the recipe selected in the Listbox, then refresh the list."""
    # Positions of the selected rows, as a tuple like (1,)
    selection = recipe_list.curselection()
    # Guard clause: curselection() returns an empty tuple () when nothing is
    # selected, which is falsy, so return exits the function early
    if not selection:
        return
    index = selection[0]
    # Look up the id at the same position and delete that recipe
    delete_recipe(recipe_ids[index])
    # Rebuild the list so it matches the database
    refresh_list()

# Button under the list that deletes the selected recipe
delete_button = tk.Button(window, text="Delete", command=delete_selected)
delete_button.pack(pady=(0, 10))

# Fill the list when the app starts
refresh_list()
# Start the event loop: keeps the window open and responding
window.mainloop()
