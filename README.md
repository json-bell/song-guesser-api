# Lyrics Similarity Game (Backend)

A semantic lyric guessing game inspired by Pedantle. Players guess words, and the system reveals lyrics/hints based on semantic similarity between guessed words and lyric tokens, aiming to guess the song

# Lyric Sources:

Taylor Swift: https://taylor-swift-api.sarbo.workers.dev/ (songs from /songs, lyrics from /lyrics/:songId)

## 🎯 Concept

Players are shown hidden song lyrics. As the player guesses words, the game uses word embeddings (FastText) to compute semantic similarity between guesses and lyric words, hinting close matches and revealing exact ones.

Each lyric token has:

- A hidden true word
- A similarity score
- A “best guess so far” based on that score
- A reveal threshold for unlocking the actual word

Example flow:

- Target lyric: `I want it that way`
- Player guesses: `need`
- System finds that `need` is semantically close to `want`
- UI updates with colour intensity based on similarity
- If similarity exceeds threshold → word is revealed

---

## 🧠 Tech Stack

- Python 3.12+
- FastAPI
- Uvicorn
- NumPy
- FastText (pretrained embeddings)
- PostgreSQL + pgvector

## How to run

### Locally

Requirements:

- psql
- corresponding pgvector - installed with

```bash
sudo apt-get update
sudo /usr/share/postgresql-common/pgdg/apt.postgresql.org.sh  # adds PostgreSQL's package source
sudo apt-get install postgresql-18 postgresql-18-pgvector
```

```bash
# Set up python env
source .venv/bin/activate

# Install requirements (production installs only requirements.txt)
pip install -r requirements-dev.txt

# create local .env (all options: .env.example), and .env.test for tests (database name must end in _test)
echo "DATABASE_URL=<your_database_url>"> .env
echo "DATABASE_URL=<your_test_database_url>"> .env.test
ENV=test make init-db

# seed songs
make reset-db

# Run dev server
make start
```

## Seeding

### Re-downloading songs

Raw songs + lyrics are persisted in the repository in `./data/songs` - we do this because of the 3rd party dependency on the below URL to ensure CI/CD isn't relying on external data, and since we're only talking about an order of ~200 songs with ~2000 characters in each file (~500KB, negligible in git)

Uses external API https://taylor-swift-api.sarbo.workers.dev/ - may throw a 429 depending on rate.

Delete the existing code (execute once at the start of the re-download):

```bash
# Delete existing directory
rm  -r ./data/songs
```

Then fetch songs, repeating as necessary with any 429 errors (skips already-downloaded songs):

```bash
make download-songs
```
