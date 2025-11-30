-- D:\data-pipeline-assigment\schema.sql

-- 1. Core Movie Table
-- Stores base movie info and enriched/calculated data.
CREATE TABLE Movie (
    movie_id        INTEGER PRIMARY KEY,
    title           TEXT NOT NULL,
    imdb_id         INTEGER UNIQUE,
    -- Enriched Data from OMDb API (Step 4)
    released        TEXT,
    director        TEXT,
    runtime         TEXT,
    language        TEXT,
    -- Calculated Data from Ratings (Step 6)
    average_rating  REAL,
    vote_count      INTEGER
);

-- 2. Genre Lookup Table (Normalization)
-- Stores a unique list of all genre names.
CREATE TABLE Genre (
    genre_id    INTEGER PRIMARY KEY,
    genre_name  TEXT UNIQUE NOT NULL
);

-- 3. Movie-Genre Mapping Table (Many-to-Many Relationship)
CREATE TABLE Movie_Genre (
    movie_id    INTEGER,
    genre_id    INTEGER,
    PRIMARY KEY (movie_id, genre_id),
    FOREIGN KEY (movie_id) REFERENCES Movie(movie_id),
    FOREIGN KEY (genre_id) REFERENCES Genre(genre_id)
);

-- 4. User Ratings Table
-- Stores the transactional data from ratings.csv.
CREATE TABLE Rating (
    user_id     INTEGER,
    movie_id    INTEGER,
    rating      REAL NOT NULL,
    timestamp   INTEGER,
    -- Composite key for efficient lookups
    PRIMARY KEY (user_id, movie_id),
    FOREIGN KEY (movie_id) REFERENCES Movie(movie_id)
);

-- 5. Optional: User Table (Good practice for normalization, though not strictly required by the data)
CREATE TABLE User (
    user_id     INTEGER PRIMARY KEY
    -- Add more fields here if available (e.g., join_date)
);

-- Note: The primary keys and foreign key constraints ensure data integrity and normalization.