-- Select and verify the target schema before running this file (see README).
-- Object names are unqualified: a session with no selected database fails.
-- Run through the mysql client without --force. Each successful DDL persists.

CREATE TABLE watch_party_status_audit (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    party_id INT UNSIGNED NOT NULL,
    old_status VARCHAR(10) NOT NULL,
    new_status VARCHAR(10) NOT NULL,
    changed_at_utc DATETIME(6) NOT NULL,
    PRIMARY KEY (id),
    KEY idx_party_audit_party_time (party_id, changed_at_utc),
    CONSTRAINT fk_party_status_audit_party FOREIGN KEY (party_id)
        REFERENCES watch_parties (id) ON DELETE RESTRICT ON UPDATE RESTRICT
) ENGINE=InnoDB DEFAULT CHARACTER SET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE SQL SECURITY INVOKER VIEW catalogue_movie_report AS
SELECT movie.id AS movie_id, movie.title, movie.release_year,
       movie.runtime_minutes, movie.is_active,
       COALESCE(genres.genre_count, 0) AS genre_count,
       COALESCE(platforms.platform_count, 0) AS platform_count
FROM movies AS movie
LEFT JOIN (
    SELECT movie_id, COUNT(*) AS genre_count
    FROM movie_genres
    GROUP BY movie_id
) AS genres ON genres.movie_id = movie.id
LEFT JOIN (
    SELECT movie_id, COUNT(*) AS platform_count
    FROM movie_platforms
    GROUP BY movie_id
) AS platforms ON platforms.movie_id = movie.id;

DELIMITER $$

-- Progress writers must lock the movie by primary key before touching history.
-- A locking read uses the current runtime even in an older read snapshot.
-- The unsigned/NOT NULL columns and foreign keys still enforce their own rules.
CREATE TRIGGER watch_history_validate_insert
BEFORE INSERT ON watch_history
FOR EACH ROW
BEGIN
    DECLARE current_runtime SMALLINT UNSIGNED DEFAULT NULL;

    SELECT runtime_minutes INTO current_runtime
    FROM movies
    WHERE id = NEW.movie_id
    FOR SHARE;

    IF NEW.minutes_watched < 0 OR NEW.minutes_watched > current_runtime THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Viewing progress exceeds the allowed runtime range';
    END IF;
END$$

-- The conflict branch of Activity's upsert also runs the update trigger.
CREATE TRIGGER watch_history_validate_update
BEFORE UPDATE ON watch_history
FOR EACH ROW
BEGIN
    DECLARE current_runtime SMALLINT UNSIGNED DEFAULT NULL;

    SELECT runtime_minutes INTO current_runtime
    FROM movies
    WHERE id = NEW.movie_id
    FOR SHARE;

    IF NEW.minutes_watched < 0 OR NEW.minutes_watched > current_runtime THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Viewing progress exceeds the allowed runtime range';
    END IF;
END$$

CREATE TRIGGER watch_parties_audit_status_update
AFTER UPDATE ON watch_parties
FOR EACH ROW
BEGIN
    IF OLD.status <> NEW.status THEN
        INSERT INTO watch_party_status_audit
            (party_id, old_status, new_status, changed_at_utc)
        VALUES (NEW.id, OLD.status, NEW.status, UTC_TIMESTAMP(6));
    END IF;
END$$

CREATE PROCEDURE get_personal_movie_recommendations(IN p_user_id INT UNSIGNED)
READS SQL DATA
SQL SECURITY INVOKER
BEGIN
    WITH user_favorites AS (
        SELECT genre_id
        FROM user_genres
        WHERE user_id = p_user_id
    ),
    favorite_count AS (
        SELECT COUNT(*) AS total
        FROM user_favorites
    ),
    genre_matches AS (
        SELECT movie_genres.movie_id,
               COUNT(DISTINCT movie_genres.genre_id) AS match_count
        FROM movie_genres
        JOIN user_favorites
            ON user_favorites.genre_id = movie_genres.genre_id
        GROUP BY movie_genres.movie_id
    ),
    popularity AS (
        SELECT movie_id, COUNT(DISTINCT user_id) AS viewer_count
        FROM watch_history
        WHERE minutes_watched > 0
        GROUP BY movie_id
    )
    SELECT movie.id, movie.title, movie.release_year,
           movie.synopsis, movie.poster_url,
           COALESCE(genre_matches.match_count, 0) AS matching_genres,
           COALESCE(popularity.viewer_count, 0) AS popularity,
           favorite_count.total > 0 AS has_favorite_genres
    FROM movies AS movie
    CROSS JOIN favorite_count
    LEFT JOIN genre_matches
        ON genre_matches.movie_id = movie.id
    LEFT JOIN popularity
        ON popularity.movie_id = movie.id
    WHERE movie.is_active = 1
        AND (
            favorite_count.total = 0
            OR COALESCE(genre_matches.match_count, 0) > 0
        )
    ORDER BY
        CASE
            WHEN favorite_count.total > 0
                THEN COALESCE(genre_matches.match_count, 0)
            ELSE 0
        END DESC,
        COALESCE(popularity.viewer_count, 0) DESC,
        movie.id;
END$$

CREATE PROCEDURE get_personal_viewing_statistics(IN p_user_id INT UNSIGNED)
READS SQL DATA
SQL SECURITY INVOKER
BEGIN
    SELECT COUNT(
               CASE WHEN history.minutes_watched > 0 THEN 1 END
           ) AS movies_started,
           COALESCE(
               SUM(
                   CASE
                       WHEN history.minutes_watched > 0
                           THEN history.minutes_watched
                       ELSE 0
                   END
               ),
               0
           ) AS total_minutes_watched,
           COUNT(
               CASE
                   WHEN movie.runtime_minutes IS NOT NULL
                       AND movie.runtime_minutes > 0
                       AND history.minutes_watched >= movie.runtime_minutes
                       THEN 1
               END
           ) AS completed_movies
    FROM watch_history AS history
    JOIN movies AS movie ON movie.id = history.movie_id
    WHERE history.user_id = p_user_id;
END$$

DELIMITER ;
