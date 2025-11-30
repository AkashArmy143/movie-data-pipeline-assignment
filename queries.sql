-- D:\data-pipeline-assigment\queries.sql

-- Analytical Query 1: Top 10 Highest Rated Movies (with a minimum of 50 votes)
-- Demonstrates using aggregated metrics (Step 6) and filtering.
SELECT
    title,
    average_rating,
    vote_count
FROM
    Movie
WHERE
    vote_count >= 50  -- Filtering out low-vote movies for better confidence
ORDER BY
    average_rating DESC, vote_count DESC
LIMIT 10;


-- Analytical Query 2: Most Prolific Directors
-- Demonstrates querying enriched data (Step 4) and grouping/counting.
SELECT
    director,
    COUNT(movie_id) AS total_movies
FROM
    Movie
WHERE
    director IS NOT NULL AND director != 'N/A'
GROUP BY
    director
ORDER BY
    total_movies DESC
LIMIT 5;


-- Analytical Query 3: Average Rating Per Genre
-- Demonstrates complex joins across three tables (Movie, Movie_Genre, Genre).
SELECT
    G.genre_name,
    AVG(M.average_rating) AS avg_genre_rating
FROM
    Movie AS M
JOIN
    Movie_Genre AS MG ON M.movie_id = MG.movie_id
JOIN
    Genre AS G ON MG.genre_id = G.genre_id
WHERE
    M.average_rating IS NOT NULL
GROUP BY
    G.genre_name
ORDER BY
    avg_genre_rating DESC;


-- Analytical Query 4: Find the most active user (most ratings submitted)
-- Demonstrates using the large Rating table and grouping.
SELECT
    user_id,
    COUNT(movie_id) AS ratings_submitted
FROM
    Rating
GROUP BY
    user_id
ORDER BY
    ratings_submitted DESC
LIMIT 5;