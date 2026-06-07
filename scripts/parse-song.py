import json
import sys
import os

from app.services.tokens import LyricConverter
from app.services.embed_service import EmbedService
from app.core.embedder import FastTextEmbedder


embedder = EmbedService(FastTextEmbedder("models/cc.en.300.bin"))


def parse_song(song_id: str):
    input_path = os.path.join("app", "data", "raw-songs", f"{song_id}.json")
    with open(input_path, "r", encoding="utf-8") as f:
        data = json.load(f)
        lyrics: str = data["lyrics"]

        # return lyrics

        tokens = LyricConverter(embedder).lyrics_to_tokens(lyrics)

        data["tokens"] = [t.to_dict() for t in tokens]

        # CHECK DICT ASSIGNMENT WORKS / TOKENS PARSE AS CORRECT JSON
        # Try running it I guess

        output_path = os.path.join("app", "data", "parsed-songs", f"{song_id}.json")
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"Wrote song {id} → {output_path}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python scripts/download-lyrics.py <id>")
        sys.exit(1)

    id = sys.argv[1]
    parse_song(id)
