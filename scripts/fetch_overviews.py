import asyncio
import os
import httpx
import pandas as pd
from dotenv import load_dotenv

load_dotenv()
TMDB_API_KEY = os.getenv("TMDB_API_KEY")

OUT = "data/overviews.csv"


async def fetch_overview(client, movie_id, tmdb_id):
    try:
        res = await client.get(f"https://api.themoviedb.org/3/movie/{tmdb_id}",
                               params={"api_key":TMDB_API_KEY, "language": "en-US"},)
    except httpx.HTTPError:
        return None
    if res.status_code ==200:
        return movie_id, res.json().get("overview","")
    if res.status_code == 404:
        return movie_id, ""
    return None

async def main(limit=None):
    links = pd.read_csv("data\links_clean.csv")
    links["tmdbId"] = links["tmdbId"].astype(int)
    
    if os.path.exists(OUT):
        done = pd.read_csv(OUT)["movieId"]
        links = links[~links["movieId"].isin(done)]
        
    if limit:
        links = links.head(limit)
    rows = list(links[["movieId", "tmdbId"]].itertuples(index=False))
    async with httpx.AsyncClient(timeout=20) as client:
        for i in range(0, len(rows), 30):
            batch = rows[i:i+30]
            results = await asyncio.gather(*(
            fetch_overview(client, r.movieId, r.tmdbId) for r in batch))
            good = [r for r in results if r is not None]
            pd.DataFrame(good, columns=["movieId", "overview"]).to_csv(
                OUT, mode="a", header=not os.path.exists(OUT), index=False
            )
            print(f"{i + len(batch)}/{len(rows)} - failed: {len(batch) - len(good)}")
            await asyncio.sleep(1)
if __name__ == "__main__":
    asyncio.run(main())