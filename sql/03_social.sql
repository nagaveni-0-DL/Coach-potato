-- Run in the selected project schema with foreign-key checks enabled.

-- Store streaming provider details separately from movie listings.
CREATE TABLE platforms (
    id INT UNSIGNED NOT NULL AUTO_INCREMENT,
    name VARCHAR(100) NOT NULL,
    website_url VARCHAR(2048) DEFAULT NULL,
    PRIMARY KEY (id),
    UNIQUE KEY uq_platforms_name (name),
    CONSTRAINT chk_platforms_name CHECK (CHAR_LENGTH(TRIM(name)) > 0)
) ENGINE=InnoDB DEFAULT CHARACTER SET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- Track one listing and optional watch URL per movie and platform.
CREATE TABLE movie_platforms (
    movie_id INT UNSIGNED NOT NULL,
    platform_id INT UNSIGNED NOT NULL,
    watch_url VARCHAR(2048) DEFAULT NULL,
    PRIMARY KEY (movie_id, platform_id),
    KEY idx_movie_platforms_platform_movie (platform_id, movie_id),
    CONSTRAINT fk_movie_platforms_movie FOREIGN KEY (movie_id)
        REFERENCES movies (id) ON DELETE CASCADE ON UPDATE RESTRICT,
    CONSTRAINT fk_movie_platforms_platform FOREIGN KEY (platform_id)
        REFERENCES platforms (id) ON DELETE CASCADE ON UPDATE RESTRICT
) ENGINE=InnoDB DEFAULT CHARACTER SET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- Track each platform a user currently subscribes to.
CREATE TABLE subscriptions (
    user_id INT UNSIGNED NOT NULL,
    platform_id INT UNSIGNED NOT NULL,
    added_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id, platform_id),
    KEY idx_subscriptions_platform_user (platform_id, user_id),
    CONSTRAINT fk_subscriptions_user FOREIGN KEY (user_id)
        REFERENCES users (id) ON DELETE CASCADE ON UPDATE RESTRICT,
    CONSTRAINT fk_subscriptions_platform FOREIGN KEY (platform_id)
        REFERENCES platforms (id) ON DELETE CASCADE ON UPDATE RESTRICT
) ENGINE=InnoDB DEFAULT CHARACTER SET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- Keep party scheduling, host ownership and private room codes together.
CREATE TABLE watch_parties (
    id INT UNSIGNED NOT NULL AUTO_INCREMENT,
    host_user_id INT UNSIGNED NOT NULL,
    movie_id INT UNSIGNED NOT NULL,
    title VARCHAR(120) NOT NULL,
    room_code CHAR(12) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    max_members SMALLINT UNSIGNED NOT NULL,
    status VARCHAR(10) NOT NULL DEFAULT 'scheduled',
    scheduled_at DATETIME NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_watch_parties_room_code (room_code),
    KEY idx_watch_parties_host_time (host_user_id, scheduled_at),
    KEY idx_watch_parties_movie (movie_id),
    KEY idx_watch_parties_status_time (status, scheduled_at),
    CONSTRAINT chk_watch_parties_title CHECK (CHAR_LENGTH(TRIM(title)) > 0),
    CONSTRAINT chk_watch_parties_room_code CHECK (CHAR_LENGTH(RTRIM(room_code)) = 12),
    CONSTRAINT chk_watch_parties_capacity CHECK (max_members >= 1),
    CONSTRAINT chk_watch_parties_status CHECK (CAST(status AS BINARY) IN ('scheduled', 'cancelled', 'completed')),
    CONSTRAINT fk_watch_parties_host FOREIGN KEY (host_user_id)
        REFERENCES users (id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    CONSTRAINT fk_watch_parties_movie FOREIGN KEY (movie_id)
        REFERENCES movies (id) ON DELETE RESTRICT ON UPDATE RESTRICT
) ENGINE=InnoDB DEFAULT CHARACTER SET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- Count the host and guests through membership rows. Flask inserts the host.
CREATE TABLE party_members (
    party_id INT UNSIGNED NOT NULL,
    user_id INT UNSIGNED NOT NULL,
    joined_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (party_id, user_id),
    KEY idx_party_members_user_party (user_id, party_id),
    CONSTRAINT fk_party_members_party FOREIGN KEY (party_id)
        REFERENCES watch_parties (id) ON DELETE CASCADE ON UPDATE RESTRICT,
    CONSTRAINT fk_party_members_user FOREIGN KEY (user_id)
        REFERENCES users (id) ON DELETE RESTRICT ON UPDATE RESTRICT
) ENGINE=InnoDB DEFAULT CHARACTER SET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
