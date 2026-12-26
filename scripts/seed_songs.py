"""Step 2, `make seed-songs`: every song in data/songs, tokenised, with any missing words
added to the vocabulary. Needs no model: `make embed-words` gives new words their vectors.
"""

from pathlib import Path
import json

from scripts.import_song import (
    import_song,
)


SONGS_DIR = Path("data", "songs")


def main():

    song_files = SONGS_DIR.glob("*.json")
    total_count = sum(1 for f in SONGS_DIR.iterdir() if f.is_file())
    print(f"Importing {total_count} songs...")
    processed_count = 0

    for file in song_files:
        with open(file, "r", encoding="utf-8") as f:
            processed_count += 1
            data = json.load(f)
            print(
                f"({processed_count}/{total_count}) - Importing Song with id {data['song_id']}"
            )
            import_song(
                title=data["song_title"],
                lyrics=data["lyrics"],
                external_song_id=data["song_id"],
            )


if __name__ == "__main__":
    main()
