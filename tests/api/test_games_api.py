"""End-to-end tests of the HTTP API against a real database."""

import uuid
from datetime import datetime

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from sudoku_api.db.models import Game, User

EMPTY_ENTRIES = [[0] * 9 for _ in range(9)]
EMPTY_NOTES = [[[False] * 9 for _ in range(9)] for _ in range(9)]


def stored_game(db: Session) -> Game:
    db.expire_all()
    return db.scalars(select(Game)).one()


def missing_cells(game: Game) -> list[list[int]]:
    """Entries that fill exactly the puzzle's blanks with the solution."""
    return [
        [0 if clue else answer for clue, answer in zip(puzzle_row, solution_row)]
        for puzzle_row, solution_row in zip(game.puzzle, game.solution)
    ]


def assert_utc_timestamp(value: str) -> None:
    assert value.endswith("Z")
    datetime.fromisoformat(value)


# --- starting and loading a game -------------------------------------------


@pytest.mark.parametrize(("difficulty", "blanks"), [("EASY", 40), ("MEDIUM", 48), ("HARD", 54)])
def test_start_game_returns_a_new_puzzle(client, difficulty, blanks):
    response = client.post("/api/games", json={"difficulty": difficulty})

    assert response.status_code == 201
    body = response.json()
    assert set(body) == {
        "id", "difficulty", "puzzle", "entries", "notes", "elapsedMs", "startedAt", "updatedAt",
    }
    assert body["difficulty"] == difficulty
    assert sum(row.count(0) for row in body["puzzle"]) == blanks
    assert body["entries"] == EMPTY_ENTRIES
    assert body["notes"] == EMPTY_NOTES
    assert body["elapsedMs"] == 0
    uuid.UUID(body["id"])
    assert_utc_timestamp(body["startedAt"])
    assert "solution" not in body


def test_first_request_creates_the_user_from_token_claims(client, db):
    client.post("/api/games", json={"difficulty": "EASY"})

    user = db.scalars(select(User)).one()
    assert user.auth0_id == "auth0|player-1"
    assert user.display_name == "Player One"


def test_starting_again_replaces_the_active_game(client, db):
    first = client.post("/api/games", json={"difficulty": "EASY"}).json()
    second = client.post("/api/games", json={"difficulty": "HARD"}).json()

    assert first["id"] != second["id"]
    assert stored_game(db).id == uuid.UUID(second["id"])
    assert client.get("/api/games/active").json()["difficulty"] == "HARD"


def test_get_active_game_is_404_with_empty_body_when_none(client):
    response = client.get("/api/games/active")
    assert response.status_code == 404
    assert response.content == b""


def test_get_active_game_returns_the_saved_game(client):
    started = client.post("/api/games", json={"difficulty": "MEDIUM"}).json()
    assert client.get("/api/games/active").json() == started


# --- saving progress -------------------------------------------------------


def test_save_progress_stores_entries_notes_and_time(client):
    started = client.post("/api/games", json={"difficulty": "EASY"}).json()
    entries = [row[:] for row in EMPTY_ENTRIES]
    entries[0][0] = 7
    notes = [[cell[:] for cell in row] for row in EMPTY_NOTES]
    notes[1][1][2] = True

    response = client.patch(
        "/api/games/active", json={"entries": entries, "notes": notes, "elapsedMs": 12345}
    )

    assert response.status_code == 200
    saved = response.json()
    assert saved["entries"] == entries
    assert saved["notes"] == notes
    assert saved["elapsedMs"] == 12345
    assert saved["updatedAt"] > started["updatedAt"]
    assert saved["startedAt"] == started["startedAt"]
    assert client.get("/api/games/active").json() == saved


def test_save_progress_without_a_game_is_404(client):
    response = client.patch(
        "/api/games/active", json={"entries": EMPTY_ENTRIES, "notes": EMPTY_NOTES, "elapsedMs": 1}
    )
    assert response.status_code == 404
    body = response.json()
    assert body["status"] == 404
    assert body["error"] == "Not Found"
    assert body["message"] == "No active game for user"
    assert_utc_timestamp(body["timestamp"])


# --- abandoning ------------------------------------------------------------


def test_abandon_deletes_the_game(client):
    client.post("/api/games", json={"difficulty": "EASY"})

    assert client.delete("/api/games/active").status_code == 204
    assert client.get("/api/games/active").status_code == 404


def test_abandon_without_a_game_is_still_204(client):
    assert client.delete("/api/games/active").status_code == 204


# --- completing and history ------------------------------------------------


def test_completing_with_a_valid_solution_records_history(client, db):
    client.post("/api/games", json={"difficulty": "HARD"})
    entries = missing_cells(stored_game(db))

    response = client.post(
        "/api/games/active/complete", json={"entries": entries, "elapsedMs": 98765}
    )

    assert response.status_code == 200
    entry = response.json()
    assert set(entry) == {"id", "difficulty", "elapsedMs", "completedAt"}
    assert entry["difficulty"] == "HARD"
    assert entry["elapsedMs"] == 98765
    assert_utc_timestamp(entry["completedAt"])

    assert client.get("/api/games/active").status_code == 404
    assert client.get("/api/history").json() == [entry]


def test_completing_with_a_wrong_solution_is_422_and_keeps_the_game(client, db):
    client.post("/api/games", json={"difficulty": "EASY"})
    entries = missing_cells(stored_game(db))
    # Break the grid: fill a blank with the wrong digit.
    r, c = next((r, c) for r in range(9) for c in range(9) if entries[r][c])
    entries[r][c] = entries[r][c] % 9 + 1

    response = client.post("/api/games/active/complete", json={"entries": entries, "elapsedMs": 1})

    assert response.status_code == 422
    assert response.json()["message"] == "Submitted solution is incomplete or invalid"
    assert client.get("/api/games/active").status_code == 200
    assert client.get("/api/history").json() == []


def test_completing_with_blanks_is_422(client):
    client.post("/api/games", json={"difficulty": "EASY"})
    response = client.post(
        "/api/games/active/complete", json={"entries": EMPTY_ENTRIES, "elapsedMs": 1}
    )
    assert response.status_code == 422


def test_completing_without_a_game_is_404(client):
    response = client.post(
        "/api/games/active/complete", json={"entries": EMPTY_ENTRIES, "elapsedMs": 1}
    )
    assert response.status_code == 404
    assert response.json()["message"] == "No active game to complete"


def test_history_is_newest_first(client, db):
    for difficulty in ["EASY", "MEDIUM", "HARD"]:
        client.post("/api/games", json={"difficulty": difficulty})
        entries = missing_cells(stored_game(db))
        client.post("/api/games/active/complete", json={"entries": entries, "elapsedMs": 1000})

    history = client.get("/api/history").json()
    assert [entry["difficulty"] for entry in history] == ["HARD", "MEDIUM", "EASY"]


def test_users_only_see_their_own_data(client, anonymous_client, make_token, db):
    client.post("/api/games", json={"difficulty": "EASY"})
    client.post("/api/games/active/complete", json={"entries": missing_cells(stored_game(db)), "elapsedMs": 5})
    client.post("/api/games", json={"difficulty": "MEDIUM"})

    other = {"Authorization": f"Bearer {make_token(sub='auth0|player-2')}"}
    assert anonymous_client.get("/api/games/active", headers=other).status_code == 404
    assert anonymous_client.get("/api/history", headers=other).json() == []


# --- request validation ----------------------------------------------------


@pytest.mark.parametrize(
    ("method", "path", "body", "message_part"),
    [
        ("post", "/api/games", {}, "difficulty"),
        ("post", "/api/games", {"difficulty": "IMPOSSIBLE"}, "difficulty"),
        ("patch", "/api/games/active", {"entries": EMPTY_ENTRIES, "notes": EMPTY_NOTES}, "elapsedMs"),
        ("patch", "/api/games/active", {"entries": EMPTY_ENTRIES, "notes": EMPTY_NOTES, "elapsedMs": -1}, "elapsedMs"),
        ("patch", "/api/games/active", {"entries": EMPTY_ENTRIES[:8], "notes": EMPTY_NOTES, "elapsedMs": 1}, "entries"),
        ("patch", "/api/games/active", {"entries": EMPTY_ENTRIES, "notes": [[[False] * 8] * 9] * 9, "elapsedMs": 1}, "notes"),
        ("post", "/api/games/active/complete", {"entries": [[10] * 9] * 9, "elapsedMs": 1}, "entries"),
        ("post", "/api/games/active/complete", {"elapsedMs": 1}, "entries"),
    ],
)
def test_invalid_bodies_are_400(client, method, path, body, message_part):
    response = client.request(method, path, json=body)

    assert response.status_code == 400
    error = response.json()
    assert error["status"] == 400
    assert error["error"] == "Bad Request"
    assert message_part in error["message"]


def test_malformed_json_is_400(client):
    response = client.post(
        "/api/games", content=b"{not json", headers={"Content-Type": "application/json"}
    )
    assert response.status_code == 400


# --- authentication --------------------------------------------------------


PROTECTED = [
    ("post", "/api/games"),
    ("get", "/api/games/active"),
    ("patch", "/api/games/active"),
    ("delete", "/api/games/active"),
    ("post", "/api/games/active/complete"),
    ("get", "/api/history"),
]


@pytest.mark.parametrize(("method", "path"), PROTECTED)
def test_endpoints_need_a_token(anonymous_client, method, path):
    response = anonymous_client.request(method, path)
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_token_for_another_audience_is_401(anonymous_client, make_token):
    token = make_token(aud="https://some-other-api")
    response = anonymous_client.get("/api/history", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401
    assert 'error="invalid_token"' in response.headers["WWW-Authenticate"]


def test_garbage_token_is_401(anonymous_client):
    response = anonymous_client.get("/api/history", headers={"Authorization": "Bearer nope"})
    assert response.status_code == 401


# --- health and CORS -------------------------------------------------------


def test_health_is_public(anonymous_client):
    response = anonymous_client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert_utc_timestamp(response.json()["timestamp"])
    assert anonymous_client.get("/actuator/health").json() == {"status": "UP"}


def test_cors_preflight_allows_the_web_app(anonymous_client):
    response = anonymous_client.options(
        "/api/games/active",
        headers={
            "Origin": "https://sudoku.sanyogsar.com",
            "Access-Control-Request-Method": "PATCH",
            "Access-Control-Request-Headers": "authorization,content-type",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "https://sudoku.sanyogsar.com"
    assert response.headers["access-control-allow-credentials"] == "true"
    assert response.headers["access-control-max-age"] == "3600"
    assert "PATCH" in response.headers["access-control-allow-methods"]


def test_cors_rejects_unknown_origins(anonymous_client):
    response = anonymous_client.options(
        "/api/games/active",
        headers={"Origin": "https://evil.example", "Access-Control-Request-Method": "GET"},
    )
    assert "access-control-allow-origin" not in response.headers
