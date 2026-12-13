"""Database helpers for user management and authentication."""
from werkzeug.security import check_password_hash, generate_password_hash
import db

def get_user_id(user_id):
    """Helper function for user profile page. Fetches id ad username."""
    sql = "SELECT id, username FROM users WHERE id = ?"
    res = db.query(sql, [user_id])
    return res[0] if res else None


def get_user_username(username):
    """Helper function to check if registered user exists."""
    sql = "SELECT id, username FROM users WHERE username = ?"
    res = db.query(sql, [username])
    return res[0] if res else None


def get_recipes(user_id):
    """Helper function to display recipe information for given user."""
    sql = "SELECT id, title FROM recipes WHERE user_id = ? ORDER BY id DESC"
    return db.query(sql, [user_id])



def get_recipes_paginated(user_id, page, page_size):
    """Retrieves a user's recipes with rating information."""
    sql = """SELECT r.id,
                    r.title,
                    r.description,
                    r.image,
                    COALESCE(rs.rating_count, 0) AS rating_count,
                    COALESCE(rs.avg_rating, 0) AS avg_rating
             FROM recipes AS r
             LEFT JOIN (
                 SELECT recipe_id,
                        AVG(rating) AS avg_rating,
                        COUNT(id) AS rating_count
                 FROM ratings
                 GROUP BY recipe_id
             ) AS rs ON rs.recipe_id = r.id
             WHERE r.user_id = ?
             ORDER BY r.id DESC
             LIMIT ? OFFSET ?"""

    offset = page_size * (page - 1)
    return db.query(sql, [user_id, page_size, offset])



def count_recipes(user_id):
    """Counts the total number of recipes belonging to a user."""
    sql = "SELECT COUNT(id) FROM recipes WHERE user_id = ?"
    return db.query(sql, [user_id])[0][0]


def create_user(username, password):
    """Tries to create a username with given password."""
    password_hash = generate_password_hash(password)
    sql = "INSERT INTO users (username, password_hash) VALUES (?, ?)"
    db.execute(sql, [username, password_hash])


def check_login(username, password):
    """Checks if login credentials are valid. Used to validate user for /login."""
    sql = "SELECT id, password_hash FROM users WHERE username = ?"
    res = db.query(sql, [username])

    if len(res) != 1:
        return None

    if check_password_hash(res[0]["password_hash"], password):
        return res[0]

    return None
