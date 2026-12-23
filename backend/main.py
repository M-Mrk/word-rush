from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
import json
import os
import random
import re
import sqlite3
import string
import uuid
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

DB_PATH = os.environ.get("DB_PATH", "rooms.db")
DEFAULT_CATEGORIES = ["Stadt", "Land", "Fluss"]
SINGLE_WORD_RE = re.compile(r"^[A-Za-zÄÖÜäöüß-]+$")


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def normalize_word(word: str) -> str:
    return word.strip().lower()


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
                code TEXT NOT NULL UNIQUE,
                status TEXT NOT NULL DEFAULT 'lobby',
                current_round INTEGER NOT NULL DEFAULT 0,
                categories_json TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS rounds (
                room_id TEXT NOT NULL,
                round_number INTEGER NOT NULL,
                letter TEXT NOT NULL,
                ends_at TEXT NOT NULL,
                PRIMARY KEY (room_id, round_number),
                FOREIGN KEY (room_id) REFERENCES rooms(id) ON DELETE CASCADE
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
                guesses_json TEXT NOT NULL,
                UNIQUE (room_id, round_number, user_id),
                FOREIGN KEY (room_id) REFERENCES rooms(id) ON DELETE CASCADE,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS skip_votes (
                room_id TEXT NOT NULL,
                round_number INTEGER NOT NULL,
                voter_user_id TEXT NOT NULL,
                PRIMARY KEY (room_id, round_number, voter_user_id),
                FOREIGN KEY (room_id, round_number) REFERENCES rounds(room_id, round_number) ON DELETE CASCADE,
                FOREIGN KEY (voter_user_id) REFERENCES users(id) ON DELETE CASCADE
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS guess_votes (
                room_id TEXT NOT NULL,
                round_number INTEGER NOT NULL,
                target_user_id TEXT NOT NULL,
                category TEXT NOT NULL,
                voter_user_id TEXT NOT NULL,
                vote_type TEXT NOT NULL CHECK (vote_type IN ('kick', 'upvote')),
                PRIMARY KEY (room_id, round_number, target_user_id, category, voter_user_id, vote_type),
                FOREIGN KEY (room_id, round_number) REFERENCES rounds(room_id, round_number) ON DELETE CASCADE,
                FOREIGN KEY (target_user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (voter_user_id) REFERENCES users(id) ON DELETE CASCADE
            )
            """
        )


def generate_room_code(conn: sqlite3.Connection) -> str:
    used = {
        r["code"]
        for r in conn.execute(
            "SELECT code FROM rooms WHERE status != 'closed'"
        ).fetchall()
    }
    available = [f"{n:03d}" for n in range(1000) if f"{n:03d}" not in used]
    if not available:
        raise HTTPException(status_code=503, detail="No 3-digit room codes available")
    return random.choice(available)


def has_strict_majority(votes: int, member_count: int) -> bool:
    return member_count > 0 and (votes * 2) > member_count


def pick_random_letter(conn: sqlite3.Connection, room_id: str, exclude: set[str] | None = None) -> str:
    used_letters = {
        r["letter"].upper()
        for r in conn.execute(
            "SELECT letter FROM rounds WHERE room_id = ?",
            (room_id,),
        ).fetchall()
    }
    if exclude:
        used_letters |= {c.upper() for c in exclude}
    pool = [c for c in string.ascii_uppercase if c not in used_letters]
    if not pool:
        pool = [c for c in string.ascii_uppercase if not exclude or c not in exclude] or list(string.ascii_uppercase)
    return random.choice(pool)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(lifespan=lifespan)


class CreateUserRequest(BaseModel):
    username: str


class CreateRoomRequest(BaseModel):
    categories: list[str] = Field(default_factory=lambda: list(DEFAULT_CATEGORIES))


class JoinRequest(BaseModel):
    room_id: str
    user_id: str


class StartRoundRequest(BaseModel):
    duration_seconds: int = Field(default=90, ge=10, le=900)


class SkipVoteRequest(BaseModel):
    user_id: str
    duration_seconds: int = Field(default=90, ge=10, le=900)


class GuessEntry(BaseModel):
    category: str
    guess: str = ""


class GuessRequest(BaseModel):
    room_id: str
    user_id: str
    round_number: int
    guesses: list[GuessEntry]


class GuessActionRequest(BaseModel):
    voter_user_id: str
    target_user_id: str
    category: str


def get_room_by_id(conn: sqlite3.Connection, room_id: str) -> sqlite3.Row:
    row = conn.execute(
        "SELECT id, code, status, current_round, categories_json FROM rooms WHERE id = ?",
        (room_id.strip(),),
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Room not found")
    return row


def require_member(conn: sqlite3.Connection, room_id: str, user_id: str) -> int:
    member = conn.execute(
        "SELECT 1 FROM room_members WHERE room_id = ? AND user_id = ?",
        (room_id, user_id),
    ).fetchone()
    if member is None:
        raise HTTPException(status_code=403, detail="User is not a member of this room")
    return conn.execute(
        "SELECT COUNT(*) AS cnt FROM room_members WHERE room_id = ?",
        (room_id,),
    ).fetchone()["cnt"]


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
def create_room(payload: CreateRoomRequest | None = None):
    categories = (
        [c.strip() for c in payload.categories if c.strip()]
        if payload and payload.categories
        else list(DEFAULT_CATEGORIES)
    )
    if not categories:
        raise HTTPException(status_code=400, detail="At least one category is required")

    room_id = str(uuid.uuid4())
    with get_db() as conn:
        code = generate_room_code(conn)
        conn.execute(
            """
            INSERT INTO rooms (id, code, status, current_round, categories_json)
            VALUES (?, ?, 'lobby', 0, ?)
            """,
            (room_id, code, json.dumps(categories)),
        )
    return {
        "room_id": room_id,
        "room_code": code,
        "status": "lobby",
        "categories": categories,
    }


@app.post("/api/join/")
def join_room(payload: JoinRequest):
    with get_db() as conn:
        room = get_room_by_id(conn, payload.room_id)
        user = conn.execute(
            "SELECT id, username FROM users WHERE id = ?",
            (payload.user_id,),
        ).fetchone()
        if user is None:
            raise HTTPException(status_code=404, detail="User not found")

        conn.execute(
            "INSERT OR IGNORE INTO room_members (room_id, user_id) VALUES (?, ?)",
            (room["id"], payload.user_id),
        )
    return {
        "status": "true",
        "room_id": room["id"],
        "user_id": payload.user_id,
    }


@app.post("/api/rooms/{room_id}/rounds/start")
def start_round(room_id: str, payload: StartRoundRequest):
    with get_db() as conn:
        room = get_room_by_id(conn, room_id)
        next_round = room["current_round"] + 1
        letter = pick_random_letter(conn, room["id"])
        ends_at_iso = (utc_now() + timedelta(seconds=payload.duration_seconds)).isoformat()

        conn.execute(
            """
            INSERT INTO rounds (room_id, round_number, letter, ends_at)
            VALUES (?, ?, ?, ?)
            """,
            (room["id"], next_round, letter, ends_at_iso),
        )
        conn.execute(
            "UPDATE rooms SET status = 'playing', current_round = ? WHERE id = ?",
            (next_round, room["id"]),
        )

    return {
        "room_id": room["id"],
        "round_number": next_round,
        "letter": letter,
        "ends_at": ends_at_iso,
        "categories": json.loads(room["categories_json"]),
    }


@app.post("/api/rooms/{room_id}/rounds/skip-vote")
def vote_skip_letter(room_id: str, payload: SkipVoteRequest):
    with get_db() as conn:
        room = get_room_by_id(conn, room_id)
        member_count = require_member(conn, room["id"], payload.user_id)

        round_num = room["current_round"]
        round_row = conn.execute(
            "SELECT letter, ends_at FROM rounds WHERE room_id = ? AND round_number = ?",
            (room["id"], round_num),
        ).fetchone()
        if round_row is None:
            raise HTTPException(status_code=404, detail="No active round")

        if utc_now() >= datetime.fromisoformat(round_row["ends_at"]):
            raise HTTPException(status_code=409, detail="Round already ended")

        conn.execute(
            """
            INSERT OR IGNORE INTO skip_votes (room_id, round_number, voter_user_id)
            VALUES (?, ?, ?)
            """,
            (room["id"], round_num, payload.user_id),
        )

        votes = conn.execute(
            "SELECT COUNT(*) AS cnt FROM skip_votes WHERE room_id = ? AND round_number = ?",
            (room["id"], round_num),
        ).fetchone()["cnt"]

        if has_strict_majority(votes, member_count):
            old_letter = round_row["letter"]
            new_letter = pick_random_letter(conn, room["id"], exclude={old_letter})
            new_ends_at = (utc_now() + timedelta(seconds=payload.duration_seconds)).isoformat()

            conn.execute(
                "DELETE FROM guesses WHERE room_id = ? AND round_number = ?",
                (room["id"], round_num),
            )
            conn.execute(
                "DELETE FROM guess_votes WHERE room_id = ? AND round_number = ?",
                (room["id"], round_num),
            )
            conn.execute(
                "DELETE FROM skip_votes WHERE room_id = ? AND round_number = ?",
                (room["id"], round_num),
            )
            conn.execute(
                """
                UPDATE rounds
                SET letter = ?, ends_at = ?
                WHERE room_id = ? AND round_number = ?
                """,
                (new_letter, new_ends_at, room["id"], round_num),
            )
            return {
                "room_id": room["id"],
                "skipped": True,
                "previous_letter": old_letter,
                "letter": new_letter,
                "ends_at": new_ends_at,
                "votes": 0,
                "members": member_count,
            }

    return {
        "room_id": room["id"],
        "skipped": False,
        "letter": round_row["letter"],
        "ends_at": round_row["ends_at"],
        "votes": votes,
        "members": member_count,
    }


@app.post("/api/guesses/")
def submit_guesses(payload: GuessRequest):
    with get_db() as conn:
        room = get_room_by_id(conn, payload.room_id)
        require_member(conn, room["id"], payload.user_id)

        round_row = conn.execute(
            "SELECT letter, ends_at FROM rounds WHERE room_id = ? AND round_number = ?",
            (room["id"], payload.round_number),
        ).fetchone()
        if round_row is None:
            raise HTTPException(status_code=404, detail="Round not found")

        ends_at = datetime.fromisoformat(round_row["ends_at"])
        if utc_now() >= ends_at:
            raise HTTPException(status_code=409, detail="Round time is up")

        required_letter = round_row["letter"].lower()
        allowed_categories = json.loads(room["categories_json"])
        allowed_set = set(allowed_categories)

        seen_categories: set[str] = set()
        by_category: dict[str, str] = {}

        for entry in payload.guesses:
            cat = entry.category.strip()
            if cat not in allowed_set:
                raise HTTPException(status_code=400, detail=f"Unknown category: {cat}")
            if cat in seen_categories:
                raise HTTPException(status_code=400, detail=f"Duplicate category: {cat}")
            seen_categories.add(cat)

            word = entry.guess.strip()
            if word:
                if any(ch.isspace() for ch in word) or not SINGLE_WORD_RE.match(word):
                    raise HTTPException(
                        status_code=400,
                        detail=f"Guess for '{cat}' must be a single word",
                    )
                if not word.lower().startswith(required_letter):
                    raise HTTPException(
                        status_code=400,
                        detail=f"Guess for '{cat}' must start with '{round_row['letter']}'",
                    )
            by_category[cat] = word

        cleaned = [
            {"category": cat, "guess": by_category.get(cat, "")}
            for cat in allowed_categories
        ]

        conn.execute(
            """
            INSERT INTO guesses (id, room_id, round_number, user_id, guesses_json)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(room_id, round_number, user_id) DO UPDATE SET
                guesses_json = excluded.guesses_json
            """,
            (
                str(uuid.uuid4()),
                room["id"],
                payload.round_number,
                payload.user_id,
                json.dumps(cleaned),
            ),
        )

    return {
        "status": "saved",
        "room_id": room["id"],
        "round_number": payload.round_number,
        "ends_at": round_row["ends_at"],
    }


def _record_guess_vote(room_id: str, round_number: int, payload: GuessActionRequest, vote_type: str):
    if vote_type == "upvote" and payload.voter_user_id == payload.target_user_id:
        raise HTTPException(status_code=400, detail="Cannot upvote your own guess")

    with get_db() as conn:
        room = get_room_by_id(conn, room_id)
        member_count = require_member(conn, room["id"], payload.voter_user_id)
        require_member(conn, room["id"], payload.target_user_id)

        allowed_categories = set(json.loads(room["categories_json"]))
        cat = payload.category.strip()
        if cat not in allowed_categories:
            raise HTTPException(status_code=400, detail="Unknown category")

        conn.execute(
            """
            INSERT OR IGNORE INTO guess_votes
                (room_id, round_number, target_user_id, category, voter_user_id, vote_type)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                room["id"],
                round_number,
                payload.target_user_id,
                cat,
                payload.voter_user_id,
                vote_type,
            ),
        )

        count = conn.execute(
            """
            SELECT COUNT(*) AS cnt FROM guess_votes
            WHERE room_id = ? AND round_number = ?
              AND target_user_id = ? AND category = ? AND vote_type = ?
            """,
            (room["id"], round_number, payload.target_user_id, cat, vote_type),
        ).fetchone()["cnt"]

        kicked = has_strict_majority(count, member_count) if vote_type == "kick" else False

    return {
        "room_id": room["id"],
        "vote_type": vote_type,
        "target_user_id": payload.target_user_id,
        "category": cat,
        "votes": count,
        "members": member_count,
        "kicked": kicked,
    }


@app.post("/api/rooms/{room_id}/rounds/{round_number}/kick-guess")
def kick_guess(room_id: str, round_number: int, payload: GuessActionRequest):
    return _record_guess_vote(room_id, round_number, payload, "kick")


@app.post("/api/rooms/{room_id}/rounds/{round_number}/upvote")
def upvote_guess(room_id: str, round_number: int, payload: GuessActionRequest):
    return _record_guess_vote(room_id, round_number, payload, "upvote")


@app.get("/api/rooms/{room_id}/rounds/{round_number}/results")
def get_round_results(room_id: str, round_number: int):
    with get_db() as conn:
        room = get_room_by_id(conn, room_id)
        round_row = conn.execute(
            "SELECT letter, ends_at FROM rounds WHERE room_id = ? AND round_number = ?",
            (room["id"], round_number),
        ).fetchone()
        if round_row is None:
            raise HTTPException(status_code=404, detail="Round not found")

        if utc_now() < datetime.fromisoformat(round_row["ends_at"]):
            raise HTTPException(status_code=409, detail="Round still in progress")

        member_rows = conn.execute(
            """
            SELECT u.id AS user_id, u.username
            FROM room_members rm
            JOIN users u ON u.id = rm.user_id
            WHERE rm.room_id = ?
            ORDER BY u.username
            """,
            (room["id"],),
        ).fetchall()
        member_count = len(member_rows)

        guess_rows = conn.execute(
            "SELECT user_id, guesses_json FROM guesses WHERE room_id = ? AND round_number = ?",
            (room["id"], round_number),
        ).fetchall()
        guesses_by_user = {
            r["user_id"]: {
                e["category"]: e["guess"]
                for e in json.loads(r["guesses_json"])
            }
            for r in guess_rows
        }

        vote_rows = conn.execute(
            """
            SELECT target_user_id, category, vote_type, COUNT(*) AS cnt
            FROM guess_votes
            WHERE room_id = ? AND round_number = ?
            GROUP BY target_user_id, category, vote_type
            """,
            (room["id"], round_number),
        ).fetchall()

    kick_counts: dict[tuple[str, str], int] = {}
    upvote_counts: dict[tuple[str, str], int] = {}
    for v in vote_rows:
        key = (v["target_user_id"], v["category"])
        if v["vote_type"] == "kick":
            kick_counts[key] = v["cnt"]
        elif v["vote_type"] == "upvote":
            upvote_counts[key] = v["cnt"]

    categories = json.loads(room["categories_json"])

    dup_counts: dict[tuple[str, str], int] = {}
    for cat in categories:
        word_users: dict[str, list[str]] = {}
        for m in member_rows:
            uid = m["user_id"]
            word = guesses_by_user.get(uid, {}).get(cat, "").strip()
            kicked = has_strict_majority(kick_counts.get((uid, cat), 0), member_count)
            if word and not kicked:
                word_users.setdefault(normalize_word(word), []).append(uid)
        for norm_word, uids in word_users.items():
            for uid in uids:
                dup_counts[(cat, norm_word)] = len(uids)

    results = []
    for m in member_rows:
        uid = m["user_id"]
        user_guesses = guesses_by_user.get(uid, {})
        entries = []
        total_points = 0.0

        for cat in categories:
            word = user_guesses.get(cat, "").strip()
            k_votes = kick_counts.get((uid, cat), 0)
            u_votes = upvote_counts.get((uid, cat), 0)
            kicked = has_strict_majority(k_votes, member_count)

            if not word or kicked:
                points = 0.0
            else:
                dup_n = dup_counts.get((cat, normalize_word(word)), 1)
                base = 100.0 / dup_n
                unique_bonus = 25.0 if dup_n == 1 else 0.0
                upvote_bonus = u_votes * 20.0
                points = round(base + unique_bonus + upvote_bonus, 2)

            total_points += points
            entries.append(
                {
                    "category": cat,
                    "guess": word,
                    "points": points,
                    "kick_votes": k_votes,
                    "kicked": kicked,
                    "upvotes": u_votes,
                }
            )

        results.append(
            {
                "user_id": uid,
                "username": m["username"],
                "total_points": round(total_points, 2),
                "guesses": entries,
            }
        )

    return {
        "room_id": room["id"],
        "round_number": round_number,
        "letter": round_row["letter"],
        "ends_at": round_row["ends_at"],
        "members": member_count,
        "categories": categories,
        "results": results,
    }
