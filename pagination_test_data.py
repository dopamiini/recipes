import sqlite3

DATABASE = "database.db"

db = sqlite3.connect(DATABASE)

# Enable foreign key constraints
db.execute("PRAGMA foreign_keys = ON")

# Delete existing recipes
db.execute("DELETE FROM recipe_categories")
db.execute("DELETE FROM recipes")

recipe_count = 1000

# Get Alice's user ID
user = db.execute(
    "SELECT id FROM users WHERE username = ?",
    ("Alice",)
).fetchone()

if user is None:
    raise Exception("User Alice does not exist!")

user_id = user[0]

title = "Chicken Pasta"
description = "A delicious homemade recipe."
ingredients = "Chicken, pasta, garlic, cream"
instructions = "Prepare ingredients and cook everything in a pan."

for i in range(1, recipe_count + 1):

    # Insert recipe
    cursor = db.execute("""
        INSERT INTO recipes
        (user_id, title, description, ingredients, instructions)
        VALUES (?, ?, ?, ?, ?)
    """, (
        user_id,
        title + str(i),
        description,
        ingredients,
        instructions,
    ))

    # Get the newly inserted recipe ID
    recipe_id = cursor.lastrowid

    # Assign category 1
    db.execute("""
        INSERT INTO recipe_categories (recipe_id, category_id)
        VALUES (?, ?)
    """, (recipe_id, 1))

    # Assign category 10
    db.execute("""
        INSERT INTO recipe_categories (recipe_id, category_id)
        VALUES (?, ?)
    """, (recipe_id, 10))

db.commit()
db.close()

print(f"Successfully created {recipe_count} recipes!")
