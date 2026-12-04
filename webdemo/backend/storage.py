"""Transactional sessions, immutable impressions, and idempotent click events."""
from __future__ import annotations

from contextlib import contextmanager
import json
from pathlib import Path
import sqlite3
from uuid import uuid4


class StoreError(Exception):
    def __init__(self, status_code: int, detail: str):
        self.status_code, self.detail = status_code, detail
        super().__init__(detail)


def encode(value):
    return json.dumps(value, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


class SessionStore:
    def __init__(self, path: Path):
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as connection:
            connection.execute("PRAGMA journal_mode=WAL")
            connection.executescript("""
                CREATE TABLE IF NOT EXISTS sessions (
                    session_id TEXT PRIMARY KEY,
                    dataset TEXT NOT NULL,
                    user_id TEXT,
                    original_history TEXT NOT NULL,
                    history TEXT NOT NULL,
                    revision INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS impressions (
                    request_id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL REFERENCES sessions(session_id),
                    revision INTEGER NOT NULL,
                    response TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS events (
                    event_id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL REFERENCES sessions(session_id),
                    request_id TEXT NOT NULL REFERENCES impressions(request_id),
                    payload TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE INDEX IF NOT EXISTS impressions_session_idx
                    ON impressions(session_id, revision);
                CREATE INDEX IF NOT EXISTS events_session_idx ON events(session_id);
                CREATE TABLE IF NOT EXISTS search_queries (
                    request_id TEXT PRIMARY KEY REFERENCES impressions(request_id),
                    session_id TEXT NOT NULL REFERENCES sessions(session_id),
                    query TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE INDEX IF NOT EXISTS search_queries_session_idx ON search_queries(session_id);
            """)

    @contextmanager
    def connect(self, write=False):
        connection = sqlite3.connect(self.path, timeout=15)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys=ON")
        try:
            if write:
                connection.execute("BEGIN IMMEDIATE")
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @staticmethod
    def session_from_row(row):
        if row is None:
            raise StoreError(404, "Không tìm thấy phiên trải nghiệm.")
        original = json.loads(row["original_history"])
        history = json.loads(row["history"])
        return {
            "session_id": row["session_id"], "dataset": row["dataset"],
            "user_id": row["user_id"], "history_ids": history,
            "original_history_ids": original, "added_item_ids": history[len(original):],
            "revision": row["revision"], "history_length_used": min(20, len(history)),
        }

    def _get(self, connection, session_id):
        row = connection.execute(
            "SELECT * FROM sessions WHERE session_id=?", (session_id,)
        ).fetchone()
        return self.session_from_row(row)

    def create(self, dataset, user_id, history):
        session_id = str(uuid4())
        with self.connect(write=True) as connection:
            connection.execute(
                "INSERT INTO sessions(session_id,dataset,user_id,original_history,history) "
                "VALUES(?,?,?,?,?)", (session_id, dataset, user_id, encode(history), encode(history)),
            )
            return self._get(connection, session_id)

    def get(self, session_id):
        with self.connect() as connection:
            return self._get(connection, session_id)

    def reset(self, session_id):
        with self.connect(write=True) as connection:
            self._get(connection, session_id)
            connection.execute(
                "UPDATE sessions SET history=original_history, revision=revision+1 WHERE session_id=?",
                (session_id,),
            )
            return self._get(connection, session_id)

    def save_impression(self, response, search_query=None):
        with self.connect(write=True) as connection:
            session = self._get(connection, response["session_id"])
            if session["revision"] != response["session_revision"]:
                raise StoreError(409, "Lịch sử đã thay đổi trong khi suy luận. Hãy chạy gợi ý lại.")
            connection.execute(
                "INSERT INTO impressions(request_id,session_id,revision,response) VALUES(?,?,?,?)",
                (response["request_id"], response["session_id"], response["session_revision"], encode(response)),
            )
            if search_query:
                connection.execute('INSERT INTO search_queries(request_id,session_id,query) VALUES(?,?,?)',
                    (response['request_id'], response['session_id'], search_query))

    def search_history(self, session_id, clear=False):
        with self.connect(write=clear) as connection:
            self._get(connection, session_id)
            if clear:
                connection.execute('DELETE FROM search_queries WHERE session_id=?', (session_id,))
            rows = connection.execute('SELECT request_id,query,created_at FROM search_queries '
                'WHERE session_id=? ORDER BY rowid DESC LIMIT 50', (session_id,)).fetchall()
            return {'items': [dict(row) for row in rows]}

    def click(self, payload):
        serialized = encode(payload)
        with self.connect(write=True) as connection:
            prior = connection.execute(
                "SELECT payload FROM events WHERE event_id=?", (payload["event_id"],)
            ).fetchone()
            if prior:
                if prior["payload"] != serialized:
                    raise StoreError(409, "event_id đã được dùng với một nội dung khác.")
                return {"duplicate": True, "session": self._get(connection, payload["session_id"])}
            session = self._get(connection, payload["session_id"])
            impression = connection.execute(
                "SELECT * FROM impressions WHERE request_id=?", (payload["request_id"],)
            ).fetchone()
            if impression is None or impression["session_id"] != payload["session_id"]:
                raise StoreError(404, "Không tìm thấy lần gợi ý thuộc phiên này.")
            if impression["revision"] != session["revision"]:
                raise StoreError(409, "Danh sách gợi ý đã cũ. Hãy chạy gợi ý lại.")
            response = json.loads(impression["response"])
            key = {'icsrec': 'baseline_items', 'srs': 'srs_items', 'search': 'search_items'}[payload['method']]
            if key not in response:
                raise StoreError(422, 'Nguồn click không khớp lượt hiển thị.')
            allowed = {item["item_id"] for item in response[key]}
            if payload["item_id"] not in allowed:
                raise StoreError(422, "Item không nằm trong cột gợi ý đã chọn.")
            if payload["item_id"] in session["history_ids"]:
                raise StoreError(409, "Item này đã có trong lịch sử.")
            if len(session["history_ids"]) >= 10000:
                raise StoreError(422, "Phiên đã đạt giới hạn 10.000 tương tác; hãy đặt lại phiên.")
            history = session["history_ids"] + [payload["item_id"]]
            connection.execute(
                "UPDATE sessions SET history=?, revision=revision+1 WHERE session_id=?",
                (encode(history), payload["session_id"]),
            )
            connection.execute(
                "INSERT INTO events(event_id,session_id,request_id,payload) VALUES(?,?,?,?)",
                (payload["event_id"], payload["session_id"], payload["request_id"], serialized),
            )
            return {"duplicate": False, "session": self._get(connection, payload["session_id"])}
