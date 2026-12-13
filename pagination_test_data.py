"""Test data module for pagination."""
import sqlite3

DATABASE = "database.db"

db = sqlite3.connect(DATABASE)

db.execute("PRAGMA foreign_keys = ON")

db.execute("DELETE FROM recipe_categories")
db.execute("DELETE FROM recipes")

RECIPE_COUNT = 1000

user = db.execute(
    "SELECT id FROM users WHERE username = ?",
    ("Alice",)
).fetchone()

if user is None:
    raise ValueError("User Alice does not exist!")

user_id = user[0]

TITLE = "Chicken Pasta"
DESCRIPTION = "A delicious homemade recipe."
INGREDIENTS = "Chicken, pasta, garlic, cream"
INSTRUCTIONS = "Prepare ingredients and cook everything in a pan."

for i in range(1, RECIPE_COUNT + 1):

    cursor = db.execute("""
        INSERT INTO recipes
        (user_id, title, description, ingredients, instructions)
        VALUES (?, ?, ?, ?, ?)
    """, (
        user_id,
        TITLE + str(i),
        DESCRIPTION,
        INGREDIENTS,
        INSTRUCTIONS,
    ))

    recipe_id = cursor.lastrowid

    db.execute("""
        INSERT INTO recipe_categories (recipe_id, category_id)
        VALUES (?, ?)
    """, (recipe_id, 1))

    db.execute("""
        INSERT INTO recipe_categories (recipe_id, category_id)
        VALUES (?, ?)
    """, (recipe_id, 10))

db.commit()
db.close()

print(f"Successfully created {RECIPE_COUNT} recipes!")
