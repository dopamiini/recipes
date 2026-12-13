"""Generate test data for indexes in the Feastly application."""
import random
import sqlite3
from pathlib import Path

random.seed(42)

DATABASE = "feastly_test.db"

USER_COUNT = 1000
RECIPE_COUNT = 20000
COMMENT_COUNT = 50000
CATEGORY_COUNT = 10

db = sqlite3.connect(DATABASE)
db.execute("PRAGMA foreign_keys = ON")

# Create tables and indexes.
schema = Path("schema.sql").read_text(encoding="utf-8")
db.executescript(schema)

# Clear existing test data.
db.execute("DELETE FROM comments")
db.execute("DELETE FROM ratings")
db.execute("DELETE FROM recipe_categories")
db.execute("DELETE FROM recipes")
db.execute("DELETE FROM categories")
db.execute("DELETE FROM users")

# Insert users.
db.executemany(
    "INSERT INTO users (username, password_hash) VALUES (?, ?)",
    [
        (f"user{i}", "test-hash")
        for i in range(1, USER_COUNT + 1)
    ]
)

# Insert categories.
db.executemany(
    """INSERT INTO categories (category_type, value)
       VALUES (?, ?)""",
    [
        ("type", f"category{i}")
        for i in range(1, CATEGORY_COUNT + 1)
    ]
)

# Insert recipes.
db.executemany(
    """INSERT INTO recipes
       (user_id, title, description, ingredients, instructions)
       VALUES (?, ?, ?, ?, ?)""",
    [
        (
            random.randint(1, USER_COUNT),
            f"Recipe {i}",
            f"Description for recipe {i}",
            "Test ingredients",
            "Test instructions"
        )
        for i in range(1, RECIPE_COUNT + 1)
    ]
)

# Assign categories to recipes.
db.executemany(
    """INSERT INTO recipe_categories (recipe_id, category_id)
       VALUES (?, ?)""",
    [
        (i, random.randint(1, CATEGORY_COUNT))
        for i in range(1, RECIPE_COUNT + 1)
    ]
)

# Insert comments.
db.executemany(
    """INSERT INTO comments (recipe_id, user_id, comment)
       VALUES (?, ?, ?)""",
    [
        (
            random.randint(1, RECIPE_COUNT),
            random.randint(1, USER_COUNT),
            f"Test comment {i}"
        )
        for i in range(1, COMMENT_COUNT + 1)
    ]
)

# Insert one rating per recipe.
db.executemany(
    """INSERT INTO ratings (recipe_id, user_id, rating)
       VALUES (?, ?, ?)""",
    [
        (
            i,
            random.randint(1, USER_COUNT),
            random.randint(1, 5)
        )
        for i in range(1, RECIPE_COUNT + 1)
    ]
)

db.commit()

# Update SQLite query planner statistics.
db.execute("ANALYZE")

db.close()

print("Test database created successfully!")
print(f"Users: {USER_COUNT}")
print(f"Recipes: {RECIPE_COUNT}")
print(f"Comments: {COMMENT_COUNT}")
print(f"Categories: {CATEGORY_COUNT}")
