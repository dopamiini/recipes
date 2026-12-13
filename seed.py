"""This module resets the database."""
import os
import sqlite3

from werkzeug.security import generate_password_hash

DATABASE = "database.db"

if os.path.exists(DATABASE):
    os.remove(DATABASE)

connection = sqlite3.connect(DATABASE)
connection.execute("PRAGMA foreign_keys = ON")

with open("schema.sql", "r", encoding="utf-8") as file:
    connection.executescript(file.read())

with open("init.sql", "r", encoding="utf-8") as file:
    connection.executescript(file.read())

password_hash = generate_password_hash("12345678")

connection.execute("""INSERT INTO users (username, password_hash)
                      VALUES (?, ?)""", ("Alice", password_hash))

with open("seed_database.sql", "r", encoding="utf-8") as file:
    connection.executescript(file.read())

connection.close()

print("Database reset and initialized successfully.")
