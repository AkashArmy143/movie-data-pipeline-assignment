A Brief Overview of the Solution

This project implements a foundational Extract, Transform, and Load (ETL) data pipeline for movie analytics. The solution is designed to handle multiple data sources, enforce a normalized data model, and enrich data using an external API before storing the final result in a database.

Key Solution Components:
Data Ingestion: Reads basic movie metadata (movies.csv) and transactional user ratings (ratings.csv) from local files.

Transformation & Normalization:

Genre Normalization (3NF): Splits and structures pipe-separated genres into two normalized tables (Genre and Movie_Genre) to eliminate redundancy and improve query performance.

Data Enrichment : Connects to the OMDb API to retrieve external metadata (like Director, Runtime, and Release Date) for movies, significantly increasing the analytical value of the dataset.

Data Loading: Utilizes SQLAlchemy and Pandas to efficiently load the processed data into a structured SQLite database. This includes using bulk loading techniques for the large ratings dataset.

Metric Calculation : Calculates key analytical metrics (Average Rating and Vote Count) and loads them back into the core Movie table, making them instantly available for reporting.

The final database schema is structured for integrity, efficiency, and to seamlessly support the analytical queries defined in the queries.sql file.

========================================================================================================================================

2. Setup and Execution Instructions
This section details the prerequisites, environment setup, and the commands required to successfully execute the ETL pipeline.

Prerequisites
Python 3.x: Installed on your system.

Data Files: The assignment's CSV files (movies.csv, links.csv, ratings.csv, etc.) must be placed inside a sub-folder named data/ in the project's root directory.

OMDb API Key: A valid API key is required for data enrichment in Step 4.

Environment Setup
It is highly recommended to use a Python virtual environment to manage dependencies.

Create and Activate Virtual Environment (Optional, but Recommended):

Bash

# Create the environment
python -m venv .venv

# Activate on Windows (PowerShell)
.\.venv\Scripts\Activate.ps1

# Activate on Linux/macOS (Bash/Zsh)
source .venv/bin/activate
Install Dependencies: The project relies on standard data processing and database libraries.

Bash

pip install pandas sqlalchemy requests
Set the API Key (Crucial Step): For security, the pipeline reads the OMDb API key from a system environment variable. This command must be run in the terminal session before running etl.py:

PowerShell

# Use this command in Windows PowerShell
$env:OMDB_API_KEY = "YOUR_KEY_HERE"
(Note: Replace "YOUR_KEY_HERE" with your actual OMDb API key.)

Run the Pipeline
Execute the main script from the root directory (your-repo-name/).

Bash

python etl.py
Upon successful execution, the script will print a step-by-step confirmation log and generate the populated SQLite database file named movie_data_pipeline.db.

Verification (Viewing Results)
To verify the successful loading of data, you can connect to the database and run the queries defined in queries.sql:

Use a VS Code extension (e.g., SQLite by Alessandro Fragnani) to open movie_data_pipeline.db.

Execute the queries in the queries.sql file to confirm that the Movie table contains the enriched metadata (director, runtime) and the calculated aggregated metrics (average_rating, vote_count).

========================================================================================================================================


3. Design Choices and Assumptions
The following design decisions were made to build a robust, efficient, and well-documented ETL pipeline that meets the project's analytical goals.

Choice

Database SQLite:
 "Chosen for its zero-configuration, file-based simplicity, making it ideal for a local, single-user assignment                                                   environment."

Python Libraries:
 "Pandas was used for high-efficiency data manipulation (merging, cleaning, aggregation). SQLAlchemy was used as the ORM/interface to manage the database connection and execute queries."

API Key Management:
 "The OMDB_API_KEY is read from a shell environment variable ($env:) rather than being hardcoded. This is a crucial security best practice, preventing sensitive credentials from being exposed in source code."

Decision and Implementation

Genre Normalization: 
"Genres were split from the pipe-separated string and normalized into two tables: Genre (lookup table) and Movie_Genre (many-to-many link table). This eliminates data redundancy, enforces integrity, and vastly improves query performance (e.g., querying for all 'Action' movies)."
Data Types: 
"Data types were strictly enforced during the load phase: movie_id and user_id as INTEGERs, and rating and average_rating as REAL/FLOAT to ensure accurate statistical calculations."
Core Movie Table: 
"The Movie table was designed as the central hub, storing base metadata, enriched data (Director/Runtime), and calculated metrics (average_rating, vote_count). This consolidation simplifies analytical queries."

Assumptions Made

1.	Data Quality: It was assumed that the integrity of the provided CSV files (movies.csv, ratings.csv, etc.) was generally high, requiring only minimal cleaning (e.g., column renaming, type casting) and no complex data cleansing or imputation.

2.	API Rate Limit: It was assumed the free OMDb API key's rate limit would be manageable with a simple time.sleep(0.2) throttling mechanism, preventing a full IP ban during the enrichment phase.

3.	Local Data: It was assumed that all required data files are static and accessible locally within the data/ subdirectory.

4. Database Initial State: It was assumed that the pipeline could use if_exists='replace' for initial development, meaning the tables are                     dropped and rebuilt on every run. (A real-world solution would require incremental logic.)

=========================================================================================================================================

4. Challenges Faced and Solutions Implemented

The development of the ETL pipeline involved overcoming several technical hurdles related to external dependencies and library compatibility. Discussing these challenges demonstrates strong problem-solving skills.

Challenge	
OMDb API Key Failure

Impact 
The pipeline failed early and consistently with a 401 Client Error: Unauthorized because the initial API key used was expired or invalid.

Solution Implemented
Refactored the code to read the key securely from the $env:OMDB_API_KEY environment variable. This adheres to best security practices and allows for quick key replacement without modifying the source code.

Challenge
SQLAlchemy Compatibility Error

Impact
When executing raw SQL UPDATE statements in the code threw a ObjectNotExecutableError.

Solution Implemented
The SQL strings were fixed by being wrapped in the text() function from SQLAlchemy (conn.execute(text(update_query))). This resolves the compatibility issue with modern SQLAlchemy versions (1.4+/2.0) and ensures the raw SQL is executed correctly.

Challenge
API Rate Limiting	

Impact
The sequential nature of the enrichment process (Step 4) risked exceeding the free OMDb API's rate limit, which could have led to a temporary block (429 error).

Solution Implemented
A mandatory time.sleep(0.2) delay was introduced between API calls. This simple throttling mechanism ensures the pipeline respects the API provider's limits while maximizing the number of successful enrichments.

Challenge
Handling Missing Data	

Impact
The OMDb API does not always return data for every imdb_id (e.g., if the movie is too obscure).	

Solution Implemented
Robust error handling was implemented within the fetch_omdb_data helper function to catch HTTP errors (like 401 and 404) and generic request exceptions, returning None and allowing the main pipeline loop to skip that update and continue processing the rest of the movies.
