class TestRandomSong:
    def test_picks_an_existing_song(self, client, seeded_song, seeded_accent_song):
        response = client.get("/songs/random")

        assert response.status_code == 200
        assert response.json()["song_id"] in {seeded_song, seeded_accent_song}

    def test_is_never_cached(self, client, seeded_song):
        response = client.get("/songs/random")

        assert response.headers["cache-control"] == "no-store"

    def test_no_songs_is_404(self, client):
        response = client.get("/songs/random")

        assert response.status_code == 404
        assert response.json()["code"] == "no_songs"
