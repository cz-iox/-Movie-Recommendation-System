import pandas as pd
import numpy as np
from sentence_transformers import SentenceTransformer

df = pd.read_csv("data/overviews.csv").dropna(subset=["overview"])
df = df.drop_duplicates("movieId")
model = SentenceTransformer("all-MiniLM-L6-v2")
emb = model.encode(
    df["overview"].tolist(),
    batch_size=64,
    show_progress_bar=True,
    normalize_embeddings=True,
)

np.save("models/plot_embeddings.npy", emb)
np.save("models/plot_movie_ids.npy", df["movieId"].to_numpy())
emb.shape