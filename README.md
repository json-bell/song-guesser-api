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
- PostgreSQL (MVP uses flat json files)

## How to run

Locally:

```bash
# Set up python env
source .venv/bin/activate

# Install requirements
pip install -r requirements.txt

# Run dev server
# TBC
```
