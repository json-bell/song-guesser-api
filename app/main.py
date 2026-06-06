from fastapi import FastAPI

app = FastAPI(title="Song Guesser")


@app.get("/")
def root():
    return {"status": "running"}
