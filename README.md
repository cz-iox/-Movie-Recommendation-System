# CineMatch — Movie Recommendation System

A full-stack movie recommender built from scratch as a learning project: from raw MovieLens data to a web app with a Python backend and a vanilla JavaScript frontend. It combines **plot-based similarity**, genre similarity and collaborative filtering.

The goal was to understand why each piece works, so most design decisions below came from hitting a real bug or limitation and fixing it.

## Features

- **Search** movies by title
- **Same-vibe recommendations** based on the movie's story (sentence embeddings), blended with genre similarity and rating. Falls back to genre-only when a movie has no plot
- **Story-based "For You"** built from the movies you picked and the ones you rated 4★ or higher, taking turns between them so one movie doesn't dominate
- **Collaborative filtering** (SVD), retrained every 24 hours on new ratings
- **Cold-start onboarding** by picking 3+ movies (KNN over similar users) or 3+ genres
- **Ratings** (1–5 stars) with a Rated Movies view; rated movies are excluded from recommendations
- **Movie details** (plot, release date, runtime, poster) from TMDB
- **Anonymous identity** through a random token stored in the browser, no login needed
- English / Arabic UI with RTL support

## How it works

| Layer | Technique |
|---|---|
| Plot similarity | TMDB overviews encoded with `all-MiniLM-L6-v2` (384 dimensions), compared by dot product of normalized vectors |
| Genre similarity | TF-IDF over genres, cosine similarity computed on demand |
| Hybrid score | `0.6 × plot + 0.25 × genre + 0.15 × weighted rating` |
| Popularity filter | "For You" (story-based) only suggests movies with at least 20 ratings |
| Collaborative filtering | scikit-surprise SVD |
| Cold start | KNN over a sparse user-item matrix, with a minimum rating overlap |
| Ranking | IMDb-style Bayesian weighted rating |

"For You" tries these in order:

1. Story-based recommendations from picked and highly rated movies
2. SVD predictions, if the user's token is already in the trained model
3. KNN (picked movies) or genre-based onboarding

## Tech stack

- **Data & ML:** Python, pandas, NumPy, SciPy, scikit-learn, scikit-surprise, sentence-transformers
- **Backend:** FastAPI, Uvicorn, httpx, APScheduler, python-dotenv
- **Frontend:** HTML, CSS, vanilla JavaScript
- **Data:** MovieLens `ml-latest-small` (~100k ratings, ~9,700 movies) and the TMDB API

## Project structure

```
movie-recommender/
├── data/
│   ├── raw/                  # MovieLens CSVs (not committed)
│   ├── overviews.csv         # fetched TMDB plots (generated)
│   └── new_ratings.csv       # ratings from app users (generated)
├── notebooks/                # EDA, feature engineering, training
├── models/                   # trained models and embeddings (generated)
├── scripts/
│   ├── fetch_overviews.py    # downloads plots from TMDB, resumable
│   ├── build_plot_emb.py     # turns plots into embeddings
│   └── retrain_svd.py        # retrains SVD with new ratings
├── api/main.py               # FastAPI app and retraining scheduler
├── frontend/                 # HTML, CSS, JS
└── requirements.txt
```

## Setup

### 1. Environment

```bash
git clone https://github.com/cz-iox/-Movie-Recommendation-System.git
cd -- -Movie-Recommendation-System
python -m venv venv
venv\Scripts\activate          # Windows
pip install -r requirements.txt
```

### 2. Dataset

Download `ml-latest-small.zip` from grouplens.org/datasets/movielens and place `movies.csv`, `ratings.csv`, `tags.csv` and `links.csv` in `data/raw/`.

### 3. TMDB key

Create `.env` in the project root:

```
TMDB_API_KEY=your_key_here
```

Copy `frontend/config.example.js` to `frontend/config.js` and add the key there too (used for posters).

### 4. Train the models

Open the notebook in `notebooks/` and use **Restart & Run All**.

### 5. Build the plot embeddings

Run from the project root:

```bash
python scripts/fetch_overviews.py
python scripts/build_plot_emb.py
```

The fetch script saves after every batch, so you can stop it and run it again. The embeddings are built once and run on CPU.

### 6. Run

```bash
uvicorn api.main:app --reload
```

API docs are at `http://127.0.0.1:8000/docs`. Then open `frontend/index.html` in a browser.

## API endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/movies/search?query=&limit=` | Search by title |
| GET | `/movies/{movie_id}/details` | TMDB details |
| GET | `/recommendations/story/{movie_id}` | Similar movies by plot, genre and rating |
| GET | `/recommendations/content/{movie_title}` | Similar movies by genre (fallback) |
| POST | `/recommendations/story-for-you` | Story-based "For You" |
| GET | `/recommendations/user/{user_id}` | SVD recommendations for a MovieLens user |
| GET | `/recommendations/for-token/{user_token}` | SVD recommendations for an app user |
| POST | `/recommendations/onboarding/movies` | KNN cold start |
| POST | `/recommendations/onboarding/genres` | Genre cold start |
| POST | `/users/new` | Issue a user token |
| POST | `/ratings` | Submit a rating |
| GET | `/ratings/{user_token}` | A user's ratings |
| GET | `/ratings/{user_token}/movies` | Rated movies with details |

## Challenges and what I learned

- **Average vs. weighted rating:** a movie with one 5★ rating outranked classics. A Bayesian average fixed it.
- **Identical genres tie at 1.0:** skipping "the first result" didn't exclude the movie itself. Exclude by identity instead.
- **Genres aren't stories:** plot embeddings connect movies that share a theme, e.g. *Creed* now leads to the *Rocky* films.
- **One strong taste can take over:** picking the best match across all liked movies buried the others. Each movie now gets its own list, mixed in turns.
- **A threshold that removed everything:** requiring 500 ratings on the small dataset filtered out every movie. Thresholds must match the data size.
- **Silent `catch` blocks hide failures:** the UI fell back to another recommender without saying why.
- **Data and models must match:** large raw files next to models trained on the small set caused confusing results.
- **Sparse data:** the user-item matrix is about 98% empty, which is why matrix factorization is used.
- **Filter before truncating:** removing rated movies after taking the top 10 returned fewer results.
- **Retrained model on disk isn't in memory:** the running API must reassign the model after retraining.
- **New users were invisible to SVD lookups:** a token-to-userId map and the `for-token` endpoint fixed it.
- **Smaller traps:** a misnamed `.env` file, `"undefined"` stored as a token in `localStorage`, duplicate function definitions, RTL star hover, CSS class collisions, and notebook path and cell-order errors.

## Known limitations

- The plot model is English-only, and the hybrid weights are not tuned.
- Movies without a TMDB overview rely on genres.
- Story-based "For You" doesn't use SVD scores yet.
- The small dataset has few ratings for many movies and misses newer releases.
- The user token doesn't sync across devices.
- The TMDB key in `frontend/config.js` is visible to anyone using the site.
- Runs locally only.

## Future improvements

- Search by description ("a boxer training for one last fight")
- "Why this recommendation?" labels
- Blend SVD into the story-based "For You"
- Proxy posters through the backend
- Docker and cloud deployment

## License

Built for educational purposes using the MovieLens dataset (GroupLens Research, University of Minnesota) and the TMDB API. This product uses the TMDB API but is not endorsed or certified by TMDB.