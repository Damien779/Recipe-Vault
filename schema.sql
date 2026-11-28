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
    FOREIGN KEY (recipe_id) REFERENCES recipes(id)     -- 4, 5, 6
);

