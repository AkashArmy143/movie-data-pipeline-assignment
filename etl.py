import os
import sqlite3
import pandas as pd
from sqlalchemy import create_engine, text # <- FIX 1: Import 'text'
import requests
import time 

# --- Configuration ---
DB_NAME = 'movie_data_pipeline.db'
SQLITE_DB_PATH = f'sqlite:///{DB_NAME}'
DATA_DIR = 'data'

# Source file paths
MOVIES_FILE = os.path.join(DATA_DIR, 'movies.csv')
LINKS_FILE = os.path.join(DATA_DIR, 'links.csv')
RATINGS_FILE = os.path.join(DATA_DIR, 'ratings.csv')

# OMDb API Configuration
API_KEY_ENV_VAR = "OMDB_API_KEY"
OMDB_API_KEY = os.environ.get(API_KEY_ENV_VAR)

# --- Database Engine Setup (Step 1) ---
try:
    print("--- Starting Movie Data ETL Pipeline ---")
    print(f"1. Setting up database connection: {DB_NAME}")
    
    # Create the SQLAlchemy engine
    engine = create_engine(SQLITE_DB_PATH)
    
    # Check for API Key
    if not OMDB_API_KEY:
        print(f"FATAL ERROR: The {API_KEY_ENV_VAR} environment variable is not set.")
        print("Please set it in your terminal using: $env:OMDB_API_KEY = 'YOUR_KEY'")
        exit(1)
        
    print(f"   API Key loaded successfully from environment variable.")

except Exception as e:
    print(f"FATAL ERROR during setup: {e}")
    exit(1)


# --- Helper Function for OMDb API Call ---
def fetch_omdb_data(imdb_id):
    """Fetches movie details from OMDb API using the environment variable key."""
    # Format IMDB ID to be 7 digits long with leading zeros (e.g., 1 -> 0000001)
    url = f"http://www.omdbapi.com/?apikey={OMDB_API_KEY}&i=tt{imdb_id:07d}&plot=short&r=json"
    try:
        response = requests.get(url, timeout=5)
        response.raise_for_status() # Raise HTTPError for bad responses (4xx or 5xx)
        return response.json()
    except requests.exceptions.HTTPError as errh:
        if response.status_code == 401:
            print(f"   API ERROR (401 Unauthorized): Check your API key. Error: {errh}")
        else:
            print(f"   API HTTP Error for tt{imdb_id:07d}: {errh}")
        return None
    except requests.exceptions.RequestException as e:
        print(f"   API Request Error for tt{imdb_id:07d}: {e}")
        return None

# --- ETL Process Start ---

# ----------------------------------------------------------------------
# 2. Extract and Load Core Movie Data (Movies & Links)
# ----------------------------------------------------------------------
print("\n2. Extracting and Loading core Movie data...")
try:
    movies_df = pd.read_csv(MOVIES_FILE)
    links_df = pd.read_csv(LINKS_FILE)

    movie_data_df = pd.merge(movies_df, links_df, on='movieId', how='left')
    movie_data_df = movie_data_df.rename(columns={'movieId': 'movie_id', 'title': 'title', 'imdbId': 'imdb_id'})
    # Ensure the Movie table is created with space for later enriched/calculated columns
    movie_data_df['released'] = None
    movie_data_df['director'] = None
    movie_data_df['runtime'] = None
    movie_data_df['language'] = None
    movie_data_df['average_rating'] = None
    movie_data_df['vote_count'] = None

    movie_data_df.to_sql('Movie', con=engine, if_exists='replace', index=False)
    print(f"   Loaded {len(movie_data_df)} records into the 'Movie' table.")

except Exception as e:
    print(f"FATAL ERROR in Step 2: {e}")
    exit(1)


# ----------------------------------------------------------------------
# 3. Normalizing and Loading Genre Data
# ----------------------------------------------------------------------
print("\n3. Normalizing and Loading Genre data...")

genres_df = movie_data_df[['movie_id', 'genres']].copy()
genres_df['genres'] = genres_df['genres'].str.split('|')
genres_df_exploded = genres_df.explode('genres')
genres_df_exploded = genres_df_exploded.rename(columns={'genres': 'genre_name'})

distinct_genres = genres_df_exploded['genre_name'].unique()
genre_lookup_df = pd.DataFrame(distinct_genres, columns=['genre_name'])
genre_lookup_df['genre_id'] = genre_lookup_df.index + 1
genre_lookup_df.to_sql('Genre', con=engine, if_exists='replace', index=False)
print(f"   Loaded {len(genre_lookup_df)} distinct genres into 'Genre' table.")

movie_genre_link = pd.merge(
    genres_df_exploded,
    genre_lookup_df,
    on='genre_name',
    how='left'
)[['movie_id', 'genre_id']]

movie_genre_link.to_sql('Movie_Genre', con=engine, if_exists='replace', index=False)
print(f"   Loaded {len(movie_genre_link)} links into 'Movie_Genre' table.")


# ----------------------------------------------------------------------
# 4. Enriching Movie Data from OMDb API
# ----------------------------------------------------------------------
print("\n4. Enriching Movie data from OMDb API...")

enrich_limit = 500 
movies_to_enrich = movie_data_df.head(enrich_limit).copy()

enriched_data = []
total_movies = len(movies_to_enrich)

for index, row in movies_to_enrich.iterrows():
    movie_id = row['movie_id']
    imdb_id = row['imdb_id']
    
    if index % 50 == 0:
        print(f"   Processing movie {index+1}/{total_movies}...")

    omdb_json = fetch_omdb_data(imdb_id)
    
    if omdb_json and omdb_json.get('Response') == 'True':
        data = {
            'movie_id': movie_id,
            'released': omdb_json.get('Released', '').replace("'", "''"), # Escape quotes
            'director': omdb_json.get('Director', '').replace("'", "''"), 
            'runtime': omdb_json.get('Runtime', '').replace("'", "''"),
            'language': omdb_json.get('Language', '').replace("'", "''")
        }
        enriched_data.append(data)
    
    time.sleep(0.2) 

enriched_df = pd.DataFrame(enriched_data)

# Update the 'Movie' table with new enriched columns
if not enriched_df.empty:
    with engine.connect() as conn:
        for _, row in enriched_df.iterrows():
            # Build the UPDATE query string
            update_query = (
                f"UPDATE Movie SET "
                f"released = '{row['released']}', "
                f"director = '{row['director']}', "
                f"runtime = '{row['runtime']}', "
                f"language = '{row['language']}' "
                f"WHERE movie_id = {row['movie_id']}"
            )
            # FIX 2: Use text() to wrap the raw SQL string
            conn.execute(text(update_query)) 
        conn.commit()
    print(f"   Updated {len(enriched_df)} movies in the 'Movie' table with OMDb data.")
else:
    print("   No movies were enriched. Check API key and rate limits.")

# ----------------------------------------------------------------------
# 5. Normalizing and Loading User Ratings Data
# ----------------------------------------------------------------------
print("\n5. Normalizing and loading User Ratings data...")

try:
    ratings_df = pd.read_csv(RATINGS_FILE)
    ratings_df.columns = ['user_id', 'movie_id', 'rating', 'timestamp']
    
    # Transformation (Type Casting)
    ratings_df['user_id'] = ratings_df['user_id'].astype(int)
    ratings_df['movie_id'] = ratings_df['movie_id'].astype(int)
    ratings_df['rating'] = ratings_df['rating'].astype(float)
    ratings_df['timestamp'] = ratings_df['timestamp'].astype(int)

    # Loading (Bulk Insert)
    table_name = 'Rating'
    CHUNK_SIZE = 100000 

    ratings_df.to_sql(
        name=table_name,
        con=engine,
        if_exists='replace',
        index=False,
        chunksize=CHUNK_SIZE
    )

    print(f"   ✅ Loaded {len(ratings_df)} entries into the '{table_name}' table successfully.")

except Exception as e:
    print(f"FATAL ERROR in Step 5 (Loading Ratings): {e}")


# ----------------------------------------------------------------------
# 6. Calculating and Loading Aggregated Metrics
# ----------------------------------------------------------------------
print("\n6. Calculating and loading aggregated metrics...")

agg_metrics = ratings_df.groupby('movie_id').agg(
    average_rating=('rating', 'mean'),
    vote_count=('rating', 'count')
).reset_index()

# Update the main Movie table with the calculated metrics
with engine.connect() as conn:
    for _, row in agg_metrics.iterrows():
        # Build the UPDATE query string
        update_query = (
            f"UPDATE Movie SET "
            f"average_rating = {row['average_rating']}, "
            f"vote_count = {row['vote_count']} "
            f"WHERE movie_id = {row['movie_id']}"
        )
        # FIX 3: Use text() to wrap the raw SQL string
        conn.execute(text(update_query)) 
    conn.commit()

print(f"   Updated {len(agg_metrics)} movies with average rating and vote counts.")


# ----------------------------------------------------------------------
# Final Step
# ----------------------------------------------------------------------
print("\n--- Movie Data ETL Pipeline finished successfully ---")