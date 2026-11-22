"""Helper functions for recipe-related database operations."""
import db


def add_recipe(user_id, form):
    """Add a recipe and its categories to the database."""
    sql = """INSERT INTO recipes
             (user_id, title, description, ingredients, instructions)
             VALUES (?, ?, ?, ?, ?)"""

    db.execute(sql, [
        user_id,
        form["title"],
        form["description"],
        form["ingredients"],
        form["instructions"],
    ])


def get_recipes():
    """Helper function for an empty search field."""
    sql = "SELECT id, user_id, title FROM recipes ORDER BY id DESC"
    return db.query(sql)


def get_recipe(recipe_id):
    """Helper function to display recipe contents for several pages."""
    sql = """SELECT users.username,
                    users.id AS user_id,
                    recipes.id,
                    recipes.title,
                    recipes.description,
                    recipes.ingredients,
                    recipes.instructions
             FROM recipes, users
             WHERE recipes.user_id = users.id AND 
                   recipes.id = ?"""
    res = db.query(sql, [recipe_id])
    return res[0] if res else None


def get_latest_recipe(user_id):
    """Fetches the newest recipe published by a user."""
    sql = """SELECT id, title, created_at
             FROM recipes
             WHERE user_id = ?
             ORDER BY id DESC
             LIMIT 1"""
    result = db.query(sql, [user_id])
    return result[0] if result else None


def update_recipe(recipe_id, form):
    """Update an existing recipe."""
    sql = """UPDATE recipes
             SET title = ?,
                 description = ?,
                 ingredients = ?,
                 instructions = ?
             WHERE id = ?"""

    db.execute(sql, [
        form["title"],
        form["description"],
        form["ingredients"],
        form["instructions"],
        recipe_id
    ])


def remove_recipe(recipe_id):
    """Handles removing a given recipe from the database."""
    sql = "DELETE FROM recipes WHERE id = ?"
    db.execute(sql, [recipe_id])


def find_recipes(query):
    """Helper function for search recipe when given search string."""
    sql = """SELECT id, title
             FROM recipes
             WHERE title LIKE ? OR description LIKE ?
             ORDER BY id DESC"""
    return db.query(sql, ["%" + query + "%", "%" + query + "%"])
