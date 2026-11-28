import sqlite3                                 # 1

SCHEMA = """
CREATE TABLE IF NOT EXISTS recipes (
    id          INTEGER  PRIMARY KEY,          -- 1
    name        TEXT     NOT NULL,          -- 2
    category    TEXT,
    servings    INTEGER,                   -- 3
    steps       TEXT,
    source_url  TEXT,
    image_url   TEXT,                   -- 4
    notes       TEXT              -- 5
);
CREATE TABLE IF NOT EXISTS ingredients (
    id         INTEGER  PRIMARY KEY,                    -- 1
    recipe_id  INTEGER  NOT NULL,                    -- 2
    name       TEXT     NOT NULL,
    amount     REAL,                             -- 3
    unit       TEXT,
    FOREIGN KEY (recipe_id) REFERENCES recipes(id) ON DELETE CASCADE    -- 4, 5, 6
);
"""

def init_db():
    conn = sqlite3.connect("recipes.db")         # 2
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA)                         # 3
    conn.commit()                               # 4
    conn.close()

def add_recipe(name, category, servings, steps):
    conn = sqlite3.connect("recipes.db")
    conn.execute("PRAGMA foreign_keys = ON")
    cursor = conn.execute(
        "INSERT INTO recipes (name, category, servings, steps) VALUES (?, ?, ?, ?)",   # 1
        (name, category, servings, steps)                                           # 2
    )
    recipe_id = cursor.lastrowid                                                         # 3
    conn.commit()                                                                     # 4
    conn.close()
    return recipe_id

def get_all_recipes():
    conn = sqlite3.connect("recipes.db")
    cursor = conn.execute("SELECT id, name, category FROM recipes")   # 1
    rows = cursor.fetchall()                                           # 2
    conn.close()
    return rows

def delete_recipe(recipe_id):
    conn = sqlite3.connect("recipes.db")
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("DELETE FROM recipes WHERE id = ?", (recipe_id,))   # 1, 2
    conn.commit()                                                   # 3
    conn.close()
    
def add_ingredient(recipe_id, name, amount, unit):
    conn = sqlite3.connect("recipes.db")
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute(
        "INSERT INTO ingredients (recipe_id, name, amount, unit) VALUES (?, ?, ?, ?)",   # 1
        (recipe_id, name, amount, unit)                                          # 2
    )
    conn.commit()
    conn.close()

def get_ingredients(recipe_id):
    conn = sqlite3.connect("recipes.db")
    cursor = conn.execute(
        "SELECT amount, unit, name FROM ingredients WHERE recipe_id = ?",             # 3
        (recipe_id,)                                                                  # 4
    )
    rows = cursor.fetchall()
    conn.close()
    return rows    

init_db()
