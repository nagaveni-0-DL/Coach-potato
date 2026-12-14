-- Run separately after installing 06_dbms_enhancements.sql.
-- Use a fresh connection exclusively for couch_potato_test.
USE couch_potato_test;
SELECT DATABASE() AS demo_schema;

-- INSERT and UPDATE, then prove that a full ROLLBACK discards both.
SET @demo_title = CONCAT('DBMS demo ', UUID());
START TRANSACTION;
INSERT INTO movies (title, release_year, runtime_minutes)
VALUES (@demo_title, 2025, 90);
SET @demo_movie_id = LAST_INSERT_ID();
UPDATE movies
SET synopsis = 'Disposable transaction demonstration.'
WHERE id = @demo_movie_id AND title = @demo_title;
SELECT id, title, synopsis
FROM movies
WHERE id = @demo_movie_id AND title = @demo_title;
ROLLBACK;
SELECT COUNT(*) AS rows_after_rollback
FROM movies
WHERE id = @demo_movie_id AND title = @demo_title;

-- DELETE and COMMIT. The temporary movie is removed within the transaction,
-- so an interrupted run leaves no committed demonstration movie behind.
START TRANSACTION;
INSERT INTO movies (title, release_year, runtime_minutes)
VALUES (@demo_title, 2025, 90);
SET @demo_movie_id = LAST_INSERT_ID();
DELETE FROM movies WHERE id = @demo_movie_id AND title = @demo_title;
SELECT ROW_COUNT() AS disposable_movies_deleted;
COMMIT;
SELECT COUNT(*) AS rows_after_commit
FROM movies
WHERE id = @demo_movie_id AND title = @demo_title;

-- JOIN 1: movie-platform associations without dropping unlisted movies.
SELECT movie.id, movie.title, platform.name AS platform_name
FROM movies AS movie
LEFT JOIN movie_platforms AS listing ON listing.movie_id = movie.id
LEFT JOIN platforms AS platform ON platform.id = listing.platform_id
WHERE movie.is_active = TRUE
ORDER BY movie.title, movie.id, platform.name;

-- JOIN 2: genres attached to active titles, with a title count per genre.
SELECT genre.id, genre.name, COUNT(*) AS active_movies
FROM genres AS genre
JOIN movie_genres AS link ON link.genre_id = genre.id
JOIN movies AS movie ON movie.id = link.movie_id
WHERE movie.is_active = TRUE
GROUP BY genre.id, genre.name
ORDER BY active_movies DESC, genre.name, genre.id;

-- Nested query 1: active titles linked to the selected genre.
SET @demo_genre_id = (SELECT MIN(id) FROM genres);
SELECT movie.id, movie.title
FROM movies AS movie
WHERE movie.is_active = TRUE
  AND EXISTS (
      SELECT 1
      FROM movie_genres AS link
      WHERE link.movie_id = movie.id AND link.genre_id = @demo_genre_id
  )
ORDER BY movie.title, movie.id;

-- Nested query 2: active titles above the mean of active films' average
-- ratings. Each reviewed film has equal weight in the benchmark.
SELECT movie.id, movie.title, COUNT(*) AS review_count, AVG(review.rating) AS mean_rating
FROM movies AS movie
JOIN reviews AS review ON review.movie_id = movie.id
WHERE movie.is_active = TRUE
GROUP BY movie.id, movie.title
HAVING AVG(review.rating) > (
    SELECT AVG(per_movie.mean_rating)
    FROM (
        SELECT active_movie.id, AVG(active_review.rating) AS mean_rating
        FROM movies AS active_movie
        JOIN reviews AS active_review ON active_review.movie_id = active_movie.id
        WHERE active_movie.is_active = TRUE
        GROUP BY active_movie.id
    ) AS per_movie
)
ORDER BY mean_rating DESC, movie.id;

-- Report view, aggregate functions, GROUP BY and HAVING.
SELECT release_year, COUNT(*) AS active_titles, AVG(runtime_minutes) AS mean_runtime,
       SUM(platform_count) AS platform_listings
FROM catalogue_movie_report
WHERE is_active = TRUE AND release_year IS NOT NULL
GROUP BY release_year
HAVING COUNT(*) >= 2
ORDER BY release_year;

-- Inspect candidate and chosen keys. A small fixture set can favour scans.
EXPLAIN SELECT id, title
FROM movies
WHERE is_active = TRUE
ORDER BY title, id;

EXPLAIN SELECT movie.id, movie.title
FROM movies AS movie
WHERE movie.is_active = TRUE
  AND EXISTS (
      SELECT 1
      FROM movie_genres AS link
      WHERE link.movie_id = movie.id AND link.genre_id = @demo_genre_id
  );

SET @sample_movie_id = (SELECT MIN(id) FROM movies WHERE is_active = TRUE);
-- EXPLAIN describes the lookup the runtime clamp uses without writing.
EXPLAIN SELECT user_id, movie_id
FROM watch_history
WHERE movie_id = @sample_movie_id AND minutes_watched > 60;
