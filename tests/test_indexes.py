"""Test database indexes in the Feastly application."""
import sqlite3
import unittest
from pathlib import Path


DATABASE = "feastly_test.db"

EXPECTED_INDEXES = {
    "recipes": "idx_recipes_user_id",
    "comments": "idx_comments_recipe_id",
    "comments_user": "idx_comments_user_id",
    "ratings": "idx_ratings_user_id",
    "recipe_categories": "idx_recipe_categories_category_id",
}


class TestDatabaseIndexes(unittest.TestCase):
    """Test the existence and usage of database indexes."""
    @classmethod
    def setUpClass(cls):
        if not Path(DATABASE).exists():
            raise FileNotFoundError(
                "Test database not found. "
                "Run generate_test_data.py first."
            )

        cls.db = sqlite3.connect(DATABASE)
        cls.db.execute("ANALYZE")

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def get_indexes(self, table):
        """Retrieve all index names associated with the specified table."""
        result = self.db.execute(
            f"PRAGMA index_list('{table}')"
        ).fetchall()

        return [row[1] for row in result]

    def get_query_plan(self, sql, parameters):
        """Retrieve the execution plan for a SQL query."""
        result = self.db.execute(
            "EXPLAIN QUERY PLAN " + sql,
            parameters
        ).fetchall()

        return " ".join(str(row[3]) for row in result)

    def test_recipes_user_index_exists(self):
        """Verify user_id index exists on the recipes table."""
        indexes = self.get_indexes("recipes")

        self.assertIn(
            EXPECTED_INDEXES["recipes"],
            indexes
        )

    def test_comments_recipe_index_exists(self):
        """Verify recipe_id index exists on the comments table."""
        indexes = self.get_indexes("comments")

        self.assertIn(
            EXPECTED_INDEXES["comments"],
            indexes
        )

    def test_comments_user_index_exists(self):
        """Verify user_id index exists on the comments table."""
        indexes = self.get_indexes("comments")

        self.assertIn(
            EXPECTED_INDEXES["comments_user"],
            indexes
        )

    def test_ratings_user_index_exists(self):
        """Verify user_id index exists on the ratings table."""
        indexes = self.get_indexes("ratings")

        self.assertIn(
            EXPECTED_INDEXES["ratings"],
            indexes
        )

    def test_recipe_categories_index_exists(self):
        """Verify category_id index exists on the recipe_categories table."""
        indexes = self.get_indexes("recipe_categories")

        self.assertIn(
            EXPECTED_INDEXES["recipe_categories"],
            indexes
        )

    def test_recipes_query_uses_index(self):
        """Verify queries filtering recipes by user_id use the expected index."""
        plan = self.get_query_plan(
            "SELECT * FROM recipes WHERE user_id = ?",
            (42,)
        )

        self.assertIn(
            "idx_recipes_user_id",
            plan
        )

    def test_comments_recipe_query_uses_index(self):
        """Verify queries filtering comments by recipe_id use the expected index."""
        plan = self.get_query_plan(
            "SELECT * FROM comments WHERE recipe_id = ?",
            (100,)
        )

        self.assertIn(
            "idx_comments_recipe_id",
            plan
        )

    def test_comments_user_query_uses_index(self):
        """Verify queries filtering comments by user_id use the expected index."""
        plan = self.get_query_plan(
            "SELECT * FROM comments WHERE user_id = ?",
            (42,)
        )

        self.assertIn(
            "idx_comments_user_id",
            plan
        )

    def test_ratings_user_query_uses_index(self):
        """Verify queries filtering ratings by user_id use the expected index."""
        plan = self.get_query_plan(
            "SELECT * FROM ratings WHERE user_id = ?",
            (42,)
        )

        self.assertIn(
            "idx_ratings_user_id",
            plan
        )

    def test_recipe_categories_query_uses_index(self):
        """Verify queries filtering recipe categories by category_id use the expected index."""
        plan = self.get_query_plan(
            "SELECT * FROM recipe_categories WHERE category_id = ?",
            (3,)
        )

        self.assertIn(
            "idx_recipe_categories_category_id",
            plan
        )


if __name__ == "__main__":
    unittest.main()
