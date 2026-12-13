"""Benchmark testing indexes."""
import shutil
import sqlite3
import statistics
import tempfile
import time
from pathlib import Path


DATABASE = "feastly_test.db"

INDEXES = [
    "idx_recipes_user_id",
    "idx_comments_recipe_id",
    "idx_comments_user_id",
    "idx_ratings_user_id",
    "idx_recipe_categories_category_id",
]

TEST_QUERIES = [
    (
        "User recipes",
        "SELECT * FROM recipes WHERE user_id = ?",
        (42,)
    ),
    (
        "Recipe comments",
        "SELECT * FROM comments WHERE recipe_id = ?",
        (100,)
    ),
    (
        "User comments",
        "SELECT * FROM comments WHERE user_id = ?",
        (42,)
    ),
    (
        "User ratings",
        "SELECT * FROM ratings WHERE user_id = ?",
        (42,)
    ),
    (
        "Category recipes",
        "SELECT * FROM recipe_categories WHERE category_id = ?",
        (3,)
    ),
]


def benchmark(db, sql, parameters):
    """Measures the execution time of a SQL query against the database."""
    times = []

    for _ in range(10):
        start = time.perf_counter()

        db.execute(sql, parameters).fetchall()

        elapsed = time.perf_counter() - start
        times.append(elapsed)

    return statistics.mean(times) * 1000


def main():
    """I am main."""
    if not Path(DATABASE).exists():
        raise FileNotFoundError(
            "Run generate_test_data.py first."
        )

    with tempfile.TemporaryDirectory() as temp_dir:
        without_path = Path(temp_dir) / "without_indexes.db"

        shutil.copy2(DATABASE, without_path)

        # Benchmark database without the five custom indexes.
        without_db = sqlite3.connect(without_path)

        for index in INDEXES:
            without_db.execute(
                f"DROP INDEX IF EXISTS {index}"
            )

        without_db.execute("ANALYZE")

        # Benchmark database with indexes.
        with_db = sqlite3.connect(DATABASE)
        with_db.execute("ANALYZE")

        print("\nPerformance comparison")
        print("-" * 65)
        print(
            f"{'Query':<22}"
            f"{'Without indexes':>20}"
            f"{'With indexes':>20}"
        )
        print("-" * 65)

        for name, sql, parameters in TEST_QUERIES:
            without_time = benchmark(
                without_db, sql, parameters
            )

            with_time = benchmark(
                with_db, sql, parameters
            )

            print(
                f"{name:<22}"
                f"{without_time:>17.3f} ms"
                f"{with_time:>17.3f} ms"
            )

        without_db.close()
        with_db.close()


if __name__ == "__main__":
    main()
