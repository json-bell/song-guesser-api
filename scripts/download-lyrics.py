import os
import json
import requests
import sys


def fetch_and_save(id: str):
    url = f"https://taylor-swift-api.sarbo.workers.dev/lyrics/{id}"

    response = requests.get(url)
    response.raise_for_status()  # raises error if request fails

    data = response.json()

    output_dir = os.path.join("app", "data", "raw-songs")
    os.makedirs(output_dir, exist_ok=True)

    output_path = os.path.join(output_dir, f"{id}.json")

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"Saved {id} → {output_path}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python scripts/download-lyrics.py <id>")
        sys.exit(1)

    id = sys.argv[1]
    fetch_and_save(id)
