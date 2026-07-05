from pathlib import Path
import time

import requests

from scripts.download_song_lyrics import fetch_and_save

SONGS_DIR = Path("data", "songs")


def fetch_and_save_all():
    SONGS_DIR.mkdir(exist_ok=True)

    url = "https://taylor-swift-api.sarbo.workers.dev/songs"

    response = requests.get(url)
    response.raise_for_status()

    songs = response.json()

    for song in songs:
        song_id = str(song["song_id"])
        output_path = SONGS_DIR / f"{song_id}.json"

        if output_path.exists():
            # idempotent - in case we get a 429 we can just
            # re-run the exact same script
            print(f"✓ Skipping {song_id} (already downloaded)")
            continue

        print(f"↓ Downloading {song_id}")

        fetch_and_save(song_id)

        # Be nice to the API - we try to avoid 429s if possible
        time.sleep(0.25)


if __name__ == "__main__":
    fetch_and_save_all()
