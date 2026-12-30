"""Step 2, `make seed-songs`: every song in data/song_ids.json, tokenised, with any missing
words added to the vocabulary. Needs no model: `make embed-words` gives new words their vectors.
"""

from pathlib import Path
import json

from scripts.import_song import (
    import_song,
)


SONG_IDS_FILE = Path("data", "song_ids.json")
SONGS_DIR = Path("data", "songs")


def parse_song_ids(raw_json: str) -> dict[int, Path]:
    """Our permanent song IDs, each with its lyrics file. An ID or file listed twice is an error."""
    # As pairs, because json.loads would silently keep only the last of a repeated ID.
    pairs = json.loads(raw_json, object_pairs_hook=list)
    song_files: dict[int, Path] = {}
    for song_id, path in pairs:
        if int(song_id) in song_files:
            raise ValueError(f"Song ID {song_id} is listed twice")
        if Path(path) in song_files.values():
            raise ValueError(f"{path} is listed twice")
        song_files[int(song_id)] = Path(path)
    return song_files


def check_files(song_files: dict[int, Path], available: set[Path]) -> None:
    """Every listed file must exist, and every file in data/songs must be listed."""
    listed = set(song_files.values())
    if missing := {path for path in listed if not path.is_file()}:
        raise ValueError(
            f"Listed in {SONG_IDS_FILE} but not found: {sorted(map(str, missing))}"
        )
    if unlisted := available - listed:
        raise ValueError(
            f"Not in {SONG_IDS_FILE}: {sorted(map(str, unlisted))}. "
            f"Add each with a new ID, from {max(song_files, default=0) + 1} up."
        )


def load_song_files() -> dict[int, Path]:
    song_files = parse_song_ids(SONG_IDS_FILE.read_text(encoding="utf-8"))
    check_files(song_files, available=set(SONGS_DIR.glob("*.json")))
    return song_files


def main() -> None:
    song_files = load_song_files()
    print(f"Importing {len(song_files)} songs...")

    for count, (song_id, path) in enumerate(song_files.items(), start=1):
        data = json.loads(path.read_text(encoding="utf-8"))
        print(f"({count}/{len(song_files)}) - {song_id}: {data['song_title']}")
        import_song(
            song_id=song_id,
            title=data["song_title"],
            lyrics=data["lyrics"],
            external_song_id=data["song_id"],
        )


if __name__ == "__main__":
    main()
