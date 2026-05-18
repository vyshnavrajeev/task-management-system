import sys
import subprocess
import sqlite3
from pathlib import Path


def _ensure_mysql_connector():
    try:
        import mysql.connector as _mysql_connector  # noqa: F401
        return
    except Exception:
        pass

    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "mysql-connector-python"])
    except Exception as exc:
        raise RuntimeError(
            "Failed to install mysql-connector-python automatically. "
            "Install it manually with: pip install mysql-connector-python"
        ) from exc


def get_db_connection():
    _ensure_mysql_connector()
    import mysql.connector as _mysql_connector
    try:
        return _mysql_connector.connect(
            host="localhost",
            user="root",
            password="",
            database="task_db"
        )
    except Exception:
        # Fallback to SQLite when MySQL server is not available.
        db_path = Path(__file__).parent / "task_db.sqlite"
        conn = sqlite3.connect(str(db_path), check_same_thread=False)
        conn.row_factory = sqlite3.Row

        # Ensure required tables exist with compatible schema
        cur = conn.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT,
                password TEXT NOT NULL
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                task_id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                description TEXT,
                priority TEXT,
                status TEXT,
                due_date TEXT,
                FOREIGN KEY(user_id) REFERENCES users(user_id)
            )
            """
        )
        conn.commit()
        # Adapter to emulate mysql-connector cursor(dictionary=True)
        class _SQLiteCursorAdapter:
            def __init__(self, cur, dictionary=False):
                self._cur = cur
                self._dictionary = dictionary

            def execute(self, *args, **kwargs):
                return self._cur.execute(*args, **kwargs)

            def executemany(self, *args, **kwargs):
                return self._cur.executemany(*args, **kwargs)

            def fetchone(self):
                row = self._cur.fetchone()
                if row is None:
                    return None
                return dict(row) if self._dictionary else tuple(row)

            def fetchall(self):
                rows = self._cur.fetchall()
                return [dict(r) for r in rows] if self._dictionary else rows

            def close(self):
                try:
                    self._cur.close()
                except Exception:
                    pass

        class _SQLiteConnectionAdapter:
            def __init__(self, conn):
                self._conn = conn

            def cursor(self, dictionary=False):
                cur = self._conn.cursor()
                return _SQLiteCursorAdapter(cur, dictionary=dictionary)

            def commit(self):
                return self._conn.commit()

            def close(self):
                return self._conn.close()

            # allow attribute access for sqlite functions if needed
            def __getattr__(self, name):
                return getattr(self._conn, name)

        return _SQLiteConnectionAdapter(conn)
