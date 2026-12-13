"""Helper functions for recipe-related database operations."""
import db

RATING_JOIN = """
    LEFT JOIN (
        SELECT recipe_id,
               AVG(rating) AS avg_rating,
               COUNT(id) AS rating_count
        FROM ratings
        GROUP BY recipe_id
    ) AS rs ON rs.recipe_id = r.id
"""


def get_all_categories():
    """Retrieves categories into dict. Used to display available category values."""
    sql = "SELECT category_type, value FROM categories ORDER BY id"
    res = db.query(sql)

    categories = {}
    for category_type, value in res:
        categories[category_type] = []
    for category_type, value in res:
        categories[category_type].append(value)

    return categories


def get_categories(recipe_id):
    """Helper function to retrieve and display categories for web pages."""
    sql = """SELECT c.category_type, c.value
             FROM recipe_categories AS rc
             JOIN categories AS c ON rc.category_id = c.id
             WHERE rc.recipe_id = ?"""
    return db.query(sql, [recipe_id])


def add_recipe(user_id, form, categories):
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

    recipe_id = db.last_insert_id()

    for category_type, value in categories:
        sql = """SELECT id FROM categories
                 WHERE category_type = ? AND value = ?"""

        res = db.query(sql, [category_type, value])

        if not res:
            raise ValueError(
                f"Category not found: {category_type}, {value}"
            )

        category_id = res[0][0]

        sql = """INSERT INTO recipe_categories (recipe_id, category_id)
             VALUES (?, ?)"""

        db.execute(sql, [recipe_id, category_id])


def get_recipes_paginated(page, page_size):
    """Retrieves paginated recipes with author and rating information."""
    sql = ("""SELECT r.id, r.user_id, r.title, r.description, r.image, u.username AS author,
              COALESCE(rs.rating_count, 0) AS rating_count,
              COALESCE(rs.avg_rating, 0) AS avg_rating
              FROM recipes AS r
              JOIN users AS u ON u.id = r.user_id"""
              + RATING_JOIN
              + """ORDER BY r.id DESC LIMIT ? OFFSET ?"""
    )

    offset = page_size * (page - 1)
    return db.query(sql, [page_size, offset])


def count_recipes():
    """Counts all recipes."""
    sql = """SELECT COUNT(id)
             FROM recipes"""
    return db.query(sql)[0][0]


def find_recipes_paginated(query, page, page_size):
    """Retrieves paginated search results with author and rating information."""
    sql = ("""SELECT r.id, r.user_id, r.title, r.description, r.image, u.username AS author,
              COALESCE(rs.rating_count, 0) AS rating_count,
              COALESCE(rs.avg_rating, 0) AS avg_rating
              FROM recipes AS r
              JOIN users AS u ON u.id = r.user_id""" 
              + RATING_JOIN 
              + """WHERE r.title LIKE ? OR r.description LIKE ? 
              ORDER BY r.id DESC LIMIT ? OFFSET ?"""
    )

    offset = page_size * (page - 1)
    search = "%" + query + "%"

    return db.query(sql, [search, search, page_size, offset])


def count_found_recipes(query):
    """Counts matching search results."""
    sql = """SELECT COUNT(id)
             FROM recipes
             WHERE title LIKE ? OR description LIKE ?"""
    search = "%" + query + "%"
    return db.query(sql, [search, search])[0][0]


def find_recipes_by_categories_paginated(
        selected_categories, query, page, page_size):
    """Retrieves paginated recipes matching selected categories."""
    conditions = []
    params = []

    for category_type, value in selected_categories:
        conditions.append(
            "(c.category_type = ? AND c.value = ?)"
        )
        params.extend([category_type, value])

    sql = ("""SELECT r.id, r.user_id, r.title, r.description, r.image, u.username AS author,
              COALESCE(rs.rating_count, 0) AS rating_count,
              COALESCE(rs.avg_rating, 0) AS avg_rating
              FROM recipes AS r
              JOIN users AS u ON u.id = r.user_id""" 
              + RATING_JOIN 
              + """
              WHERE r.id IN (
                  SELECT rc.recipe_id
                  FROM recipe_categories AS rc
                  JOIN categories AS c ON c.id = rc.category_id
                  WHERE """ 
              + " OR ".join(conditions) 
              + """
                  GROUP BY rc.recipe_id
                  HAVING COUNT(DISTINCT c.id) = ?
        )"""
    )

    params.append(len(selected_categories))

    if query:
        sql += """
            AND (r.title LIKE ? OR r.description LIKE ?)
        """
        params.extend(["%" + query + "%", "%" + query + "%"])

    sql += """
        ORDER BY r.id DESC
        LIMIT ? OFFSET ?
    """

    params.extend([
        page_size,
        page_size * (page - 1)
    ])

    return db.query(sql, params)


def count_recipes_by_categories(selected_categories, query=""):
    """Counts recipes matching selected categories."""
    conditions = []
    params = []

    for category_type, value in selected_categories:
        conditions.append(
            "(categories.category_type = ? AND categories.value = ?)"
        )
        params.extend([category_type, value])

    sql = """
        SELECT COUNT(*)
        FROM (
            SELECT recipes.id
            FROM recipes
            JOIN recipe_categories
                ON recipes.id = recipe_categories.recipe_id
            JOIN categories
                ON recipe_categories.category_id = categories.id
            WHERE (""" + " OR ".join(conditions) + ")"

    if query:
        sql += """
            AND (
                recipes.title LIKE ?
                OR recipes.description LIKE ?
            )"""
        params.extend(["%" + query + "%", "%" + query + "%"])

    sql += """
        GROUP BY recipes.id
        HAVING COUNT(DISTINCT categories.id) = ?
        ) AS matching_recipes"""

    params.append(len(selected_categories))

    return db.query(sql, params)[0][0]


def get_recipes():
    """Helper function for an empty search field."""
    sql = "SELECT id, user_id, title FROM recipes ORDER BY id ASC"
    return db.query(sql)


def get_recipe(recipe_id):
    """Helper function to display recipe contents for several pages."""
    sql = """SELECT users.username,
                    users.id AS user_id,
                    recipes.id,
                    recipes.title,
                    recipes.description,
                    recipes.ingredients,
                    recipes.instructions,
                    recipes.image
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

    sql = """DELETE FROM recipe_categories
         WHERE recipe_id = ?"""
    db.execute(sql, [recipe_id])

    for category_type, value in form["categories"]:

        sql = """SELECT id FROM categories
                 WHERE category_type = ? AND value = ?"""
        res = db.query(sql, [category_type, value])

        if res:
            category_id = res[0]["id"]

            sql = """INSERT INTO recipe_categories
                     (recipe_id, category_id)
                     VALUES (?, ?)"""
            db.execute(sql, [recipe_id, category_id])

def remove_recipe(recipe_id):
    """Handles removing a given recipe from the database."""
    sql = "DELETE FROM recipes WHERE id = ?"
    db.execute(sql, [recipe_id])


def get_rating(recipe_id):
    """Calculates avg. rating and total ratings for recipe, then rendered on show_recipe.html."""
    sql = """
        SELECT AVG(rating), COUNT(*)
        FROM ratings
        WHERE recipe_id = ?"""
    result = db.query(sql, (recipe_id,))[0]
    return result[0], result[1]


def get_ratings(recipe_id):
    """Fetches all newest ratings for given recipe and users who rated it."""
    sql = """SELECT ratings.id,
                    ratings.user_id,
                    ratings.rating,
                    users.username
             FROM ratings
             JOIN users ON ratings.user_id = users.id
             WHERE ratings.recipe_id = ?
             ORDER BY ratings.id DESC"""
    return db.query(sql, [recipe_id])


def get_user_rating(recipe_id, user_id):
    """Checks if user has rated recipe. Returns ratings id and score or None."""
    sql = """SELECT id, rating
             FROM ratings
             WHERE recipe_id = ? AND user_id = ?"""
    res = db.query(sql, [recipe_id, user_id])
    return res[0] if res else None


def get_rating_by_id(rating_id):
    """Rating lookup by id and returns associated recipe and user."""
    sql = """SELECT recipe_id, user_id
             FROM ratings
             WHERE id = ?"""
    res = db.query(sql, [rating_id])
    return res[0] if res else None


def add_rating(recipe_id, user_id, rating):
    """Adds a rating to a recipe by given user."""
    sql = """INSERT INTO ratings (recipe_id, user_id, rating)
             VALUES (?, ?, ?)"""
    db.execute(sql, [recipe_id, user_id, rating])


def update_rating(rating_id, user_id, rating):
    """Updates the rating for a recipe by given user."""
    sql = """UPDATE ratings
             SET rating = ?
             WHERE id = ? AND user_id = ?"""
    db.execute(sql, [rating, rating_id, user_id])


def remove_rating(rating_id, user_id):
    """Removes the ratings for a recipe by given user."""
    sql = """DELETE FROM ratings
             WHERE id = ? AND user_id = ?"""
    db.execute(sql, [rating_id, user_id])


def get_comments(recipe_id, page, page_size):
    """Retrieves paginated user comments for a given recipe."""
    sql = """SELECT comments.id,
                    comments.user_id,
                    comments.comment,
                    comments.created_at,
                    users.username
             FROM comments
             JOIN users ON comments.user_id = users.id
             WHERE comments.recipe_id = ?
             ORDER BY comments.id DESC
             LIMIT ? OFFSET ?"""
    limit = page_size
    offset = page_size * (page - 1)
    return db.query(sql, [recipe_id, limit, offset])


def count_comments(recipe_id):
    """Counts all comments for a given recipe."""
    sql = """SELECT COUNT(id)
             FROM comments
             WHERE recipe_id = ?"""
    return db.query(sql, [recipe_id])[0][0]


def get_latest_comment(recipe_id):
    """Retrieves the latest comment for a given recipe."""
    sql = """SELECT comments.id,
                    comments.user_id,
                    comments.comment,
                    comments.created_at,
                    users.username
             FROM comments
             JOIN users ON comments.user_id = users.id
             WHERE comments.recipe_id = ?
             ORDER BY comments.id DESC
             LIMIT 1"""
    result = db.query(sql, [recipe_id])
    return result[0] if result else None


def get_comment_by_id(comment_id):
    """Retrieves user comment for recipe by comment id."""
    sql = """SELECT id, recipe_id, user_id, comment
             FROM comments
             WHERE id = ?"""
    res = db.query(sql, [comment_id])
    return res[0] if res else None


def add_comment(recipe_id, user_id, comment):
    """ Adds a user comment to a recipe."""
    sql = """INSERT INTO comments (recipe_id, user_id, comment)
             VALUES (?, ?, ?)"""
    db.execute(sql, [recipe_id, user_id, comment])


def update_comment(comment_id, user_id, new_comment):
    """Updates a user comment for a recipe."""
    sql = """UPDATE comments
             SET comment = ?
             WHERE id = ? AND user_id = ?"""
    db.execute(sql, [new_comment, comment_id, user_id])


def remove_comment(comment_id, user_id):
    """Removes a user comment from a recipe."""
    sql = """DELETE FROM comments
             WHERE id = ? AND user_id = ?"""
    db.execute(sql, [comment_id, user_id])


def get_recipes_with_ratings():
    """Retrieves recipes with their owner and rating information."""
    sql = """SELECT r.title, r.description, r.image, u.username AS author,
             COALESCE(rs.rating_count, 0) AS rating_count,
             COALESCE(rs.avg_rating, 0) AS avg_rating
             FROM recipes AS r
             JOIN users AS u ON u.id = r.user_id
             LEFT JOIN (
                 SELECT recipe_id, AVG(rating) AS avg_rating,
                        COUNT(id) AS rating_count
                 FROM ratings
                 GROUP BY recipe_id
             ) AS rs ON rs.recipe_id = r.id
             ORDER BY r.id DESC"""
    return db.query(sql)


def save_image(recipe_id, image_data):
    """Saves an image to a recipe."""
    sql = "UPDATE recipes SET image = ? WHERE id = ?"
    db.execute(sql, [image_data, recipe_id])


def remove_image(recipe_id):
    """Removes the image belonging to a recipe."""
    sql = "UPDATE recipes SET image = NULL WHERE id = ?"
    db.execute(sql, [recipe_id])
