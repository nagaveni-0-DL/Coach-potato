-- Run in the selected project schema with foreign-key checks enabled.

-- Deactivate movies through is_active to preserve related records.
CREATE TABLE movies (
    id INT UNSIGNED NOT NULL AUTO_INCREMENT,
    title VARCHAR(255) NOT NULL,
    release_year SMALLINT UNSIGNED DEFAULT NULL,
    runtime_minutes SMALLINT UNSIGNED NOT NULL,
    synopsis TEXT DEFAULT NULL,
    poster_url VARCHAR(2048) DEFAULT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    tmdb_id INT UNSIGNED DEFAULT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_movies_tmdb_id (tmdb_id),
    KEY idx_movies_active_title (is_active, title),
    CONSTRAINT chk_movies_title CHECK (CHAR_LENGTH(TRIM(title)) > 0),
    CONSTRAINT chk_movies_runtime CHECK (runtime_minutes > 0),
    CONSTRAINT chk_movies_active CHECK (is_active IN (0, 1)),
    CONSTRAINT chk_movies_release_year CHECK (release_year >= 1888),
    CONSTRAINT chk_movies_tmdb_id CHECK (tmdb_id > 0)
) ENGINE=InnoDB DEFAULT CHARACTER SET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- Store the shared genre vocabulary once.
CREATE TABLE genres (
    id INT UNSIGNED NOT NULL AUTO_INCREMENT,
    name VARCHAR(60) NOT NULL,
    PRIMARY KEY (id),
    UNIQUE KEY uq_genres_name (name),
    CONSTRAINT chk_genres_name CHECK (CHAR_LENGTH(TRIM(name)) > 0)
) ENGINE=InnoDB DEFAULT CHARACTER SET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- Assign each genre to a movie at most once.
CREATE TABLE movie_genres (
    movie_id INT UNSIGNED NOT NULL,
    genre_id INT UNSIGNED NOT NULL,
    PRIMARY KEY (movie_id, genre_id),
    KEY idx_movie_genres_genre_movie (genre_id, movie_id),
    CONSTRAINT fk_movie_genres_movie FOREIGN KEY (movie_id)
        REFERENCES movies (id) ON DELETE CASCADE ON UPDATE RESTRICT,
    CONSTRAINT fk_movie_genres_genre FOREIGN KEY (genre_id)
        REFERENCES genres (id) ON DELETE CASCADE ON UPDATE RESTRICT
) ENGINE=InnoDB DEFAULT CHARACTER SET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- Accounts owns favourites. Create them here after both parent tables exist.
CREATE TABLE user_genres (
    user_id INT UNSIGNED NOT NULL,
    genre_id INT UNSIGNED NOT NULL,
    PRIMARY KEY (user_id, genre_id),
    KEY idx_user_genres_genre_user (genre_id, user_id),
    CONSTRAINT fk_user_genres_user FOREIGN KEY (user_id)
        REFERENCES users (id) ON DELETE CASCADE ON UPDATE RESTRICT,
    CONSTRAINT fk_user_genres_genre FOREIGN KEY (genre_id)
        REFERENCES genres (id) ON DELETE CASCADE ON UPDATE RESTRICT
) ENGINE=InnoDB DEFAULT CHARACTER SET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
