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
    amount     REAL,
    unit       TEXT,
    FOREIGN KEY (recipe_id) REFERENCES recipes(id) ON DELETE CASCADE
);

