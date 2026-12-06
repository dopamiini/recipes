# Overall comments
Overall, a good project with a decent user interface. The application is very intuitive and easy to use. The GitHub pages are tidy and the README is informative. The setup instructions work as intended and the application runs without problems. The project achieves a Pylint score of 9.83/10, with no major issues. The main functional requirements appear to have been implemented and work as documented. Two very minor UI issues are:

- The `Peruuta`button on the `new_movie` page redirects to the main page instead of the previous page.
- Every movie should have a director associated with it. This is a major faux pas for a movie app.
- Movie descriptions can be 1000 characters, but aren't wrapped and cause text to overflow the page.

# Issues with the code

 Overall, the code is structured and well-written; perhaps a bit compact in places. The database and stylesheet seem fine. The project demonstrates good security practices: it uses parameterized SQL queries, hashed passwords, implements CSRF protection for forms, and includes server-side input validation. Pagination seems to be implemented properly. Testing and the code review did not reveal significant problems. A few improvements worth considering are listed below, with the non-atomic database transactions being the most pertinent.

## Data integrity
In `movies.py`, the `add_movie()` method doesn't perform all database operations within a single atomic transaction. The movie details and genre are committed separately. So inserting the genre might fail, while the rest of the movie record may have been saved. A fix would be to wrap these operations in a single atomic database transaction. To ensure that either all related changes are committed or none are applied. The same issue also applies to `update_movie()` and `remove_movie()`.

## Logout CSRF protection
In `app.py`, the `logout` route currently uses GET while modifying the user's session. An external website could exploit this. A fix would be to change the logout route to accept POST requests and to add CSRF validation.

## Minimum password length
In `app.py`, the registration validation enforces a maximum password length. However,   there is no minimum length requirement. It would be a good idea to have a minimum password length, for example 12 characters, that is enforced on the server side.

## Indexes

In `schema.sql`, two of the indexes might be redundant. The UNIQUE constraints on `(movie_id, user_id)` in the `reviews` table and on `(movie_id, genre_id)` in the `movie_genres` table automatically create composite indexes. As `movie_id` is the first column in both indexes, they both already support queries that filter by `movie_id`. Therefore, the following indexes can possibly be removed:

```sql
CREATE INDEX idx_reviews_movie_id ON reviews (movie_id);
CREATE INDEX idx_movie_genres_movie_id ON movie_genres (movie_id);
```

An additional index on `genre_id` could be useful, if the application frequently searches for movies by genre:

```sql
CREATE INDEX idx_movie_genres_genre_id
ON movie_genres (genre_id);
```

## Cascading deletes

In `schema.sql`, the foreign keys don't use `ON DELETE CASCADE`. When a movie is deleted, its reviews and genre associations are deleted separately in `movies.py`. A possible improvement is to let the database handle this through cascading deletes. This could simplify the application code and help maintain data integrity.