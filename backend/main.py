from contextlib import asynccontextmanager
import sqlite3
import uuid
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

DB_PATH = "rooms.db"


def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    with get_db() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS rooms (
                id TEXT PRIMARY KEY,
                status TEXT NOT NULL DEFAULT 'open',
                current_round INTEGER NOT NULL DEFAULT 1,
                letter TEXT
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                username TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS room_members (
                room_id TEXT NOT NULL,
                user_id TEXT NOT NULL,
                PRIMARY KEY (room_id, user_id),
                FOREIGN KEY (room_id) REFERENCES rooms(id) ON DELETE CASCADE,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS guesses (
                id TEXT PRIMARY KEY,
                room_id TEXT NOT NULL,
                round_number INTEGER NOT NULL,
                user_id TEXT NOT NULL,
                city TEXT NOT NULL DEFAULT '',
                country TEXT NOT NULL DEFAULT '',
                river TEXT NOT NULL DEFAULT '',
                UNIQUE (room_id, round_number, user_id),
                FOREIGN KEY (room_id) REFERENCES rooms(id) ON DELETE CASCADE,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
            """
        )


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(lifespan=lifespan)


class CreateUserRequest(BaseModel):
    username: str


class JoinRequest(BaseModel):
    room_id: str
    user_id: str


class GuessRequest(BaseModel):
    room_id: str
    user_id: str
    round_number: int = 1
    city: str = ""
    country: str = ""
    river: str = ""


@app.post("/api/users/")
def create_user(payload: CreateUserRequest):
    user_id = str(uuid.uuid4())
    username = payload.username.strip()
    if not username:
        raise HTTPException(status_code=400, detail="Username cannot be empty")
    with get_db() as conn:
        conn.execute(
            "INSERT INTO users (id, username) VALUES (?, ?)",
            (user_id, username),
        )
    return {"user_id": user_id, "username": username}


@app.post("/api/create/")
def create_room():
    room_id = str(uuid.uuid4())
    with get_db() as conn:
        conn.execute(
            "INSERT INTO rooms (id, status, current_round) VALUES (?, ?, ?)",
            (room_id, "open", 1),
        )
    return {"room_id": room_id, "status": "open", "current_round": 1}


@app.post("/api/join/")
def join_room(payload: JoinRequest):
    with get_db() as conn:
        room = conn.execute("SELECT id FROM rooms WHERE id = ?", (payload.room_id,)).fetchone()
        if room is None:
            raise HTTPException(status_code=404, detail="Room not found")

        user = conn.execute("SELECT id, username FROM users WHERE id = ?", (payload.user_id,)).fetchone()
        if user is None:
            raise HTTPException(status_code=404, detail="User not found")

        conn.execute(
            "INSERT OR IGNORE INTO room_members (room_id, user_id) VALUES (?, ?)",
            (payload.room_id, payload.user_id),
        )
    return {"status": "true", "room_id": payload.room_id, "user_id": payload.user_id}


@app.post("/api/guesses/")
def submit_guesses(payload: GuessRequest):
    with get_db() as conn:
        member = conn.execute(
            "SELECT 1 FROM room_members WHERE room_id = ? AND user_id = ?",
            (payload.room_id, payload.user_id),
        ).fetchone()
        if member is None:
            raise HTTPException(status_code=403, detail="User is not a member of this room")

        guess_id = str(uuid.uuid4())
        conn.execute(
            """
            INSERT INTO guesses (id, room_id, round_number, user_id, city, country, river)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(room_id, round_number, user_id) DO UPDATE SET
                city = excluded.city,
                country = excluded.country,
                river = excluded.river
            """,
            (
                guess_id,
                payload.room_id,
                payload.round_number,
                payload.user_id,
                payload.city.strip(),
                payload.country.strip(),
                payload.river.strip(),
            ),
        )
    return {
        "status": "saved",
        "room_id": payload.room_id,
        "round_number": payload.round_number,
        "user_id": payload.user_id,
    }


@app.get("/api/rooms/{room_id}/rounds/{round_number}/results")
def get_round_results(room_id: str, round_number: int):
    with get_db() as conn:
        room = conn.execute("SELECT id, status FROM rooms WHERE id = ?", (room_id,)).fetchone()
        if room is None:
            raise HTTPException(status_code=404, detail="Room not found")

        if room["status"] != "finished":
            raise HTTPException(status_code=409, detail="Round is still in progress")

        rows = conn.execute(
            """
            SELECT u.id AS user_id, u.username, g.city, g.country, g.river
            FROM room_members rm
            JOIN users u ON u.id = rm.user_id
            LEFT JOIN guesses g
                ON g.room_id = rm.room_id
               AND g.user_id = rm.user_id
               AND g.round_number = ?
            WHERE rm.room_id = ?
            ORDER BY u.username
            """,
            (round_number, room_id),
        ).fetchall()

    return {
        "room_id": room_id,
        "round_number": round_number,
        "results": [
            {
                "user_id": r["user_id"],
                "username": r["username"],
                "city": r["city"] or "",
                "country": r["country"] or "",
                "river": r["river"] or "",
            }
            for r in rows
        ],
    }
