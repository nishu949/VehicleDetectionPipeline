"""
db_writer.py
------------
Asynchronous PostgreSQL writer.

The video loop calls insert_vehicle_event(), which only puts the event in a
queue and returns immediately. A background thread takes events from the
queue and writes them to PostgreSQL, so the video never freezes on a slow
database write.

Settings come from environment variables (or a .env file), so no password
is stored in the code.
"""

import os
import queue
import threading
from datetime import datetime, timezone

import psycopg2

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # python-dotenv is optional; plain environment variables still work

DB_CONFIG = dict(
    host=os.getenv("DB_HOST", "127.0.0.1"),
    port=os.getenv("DB_PORT", "5433"),
    dbname=os.getenv("DB_NAME", "vehicle_analytics"),
    user=os.getenv("DB_USER", "vehicle_user"),
    password=os.getenv("DB_PASSWORD", ""),
)

INSERT_SQL = (
    "INSERT INTO vehicle_events (vehicle_id, color, direction, event_timestamp) "
    "VALUES (%s, %s, %s, %s)"
)

# Waiting line of events that still need to be written
_events = queue.Queue(maxsize=1000)


def _worker():
    """Background thread: take events from the queue and save them."""
    connection = None

    while True:
        event = _events.get()
        try:
            # (Re)connect if we have no open connection
            if connection is None or connection.closed:
                connection = psycopg2.connect(**DB_CONFIG)

            with connection.cursor() as cursor:
                cursor.execute(INSERT_SQL, event)
            connection.commit()
            print(f"Vehicle event saved: ID {event[0]} ({event[1]}, {event[2]})")

        except Exception as error:
            print("Database insertion failed:", error)
            if connection is not None and not connection.closed:
                connection.rollback()
        finally:
            _events.task_done()


threading.Thread(target=_worker, daemon=True).start()


def insert_vehicle_event(vehicle_id, color, direction):
    """Queue one line-crossing event. Returns immediately (non-blocking)."""
    # Timestamp is taken NOW, at the moment of crossing, not at write time
    event = (int(vehicle_id), color, direction, datetime.now(timezone.utc))
    try:
        _events.put_nowait(event)
    except queue.Full:
        print("Event queue full, event dropped")


def flush(timeout=5):
    """Wait (up to timeout seconds) for queued events to be written."""
    waiter = threading.Thread(target=_events.join, daemon=True)
    waiter.start()
    waiter.join(timeout)


if __name__ == "__main__":
    # Quick connection test:  python db_writer.py
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        print("Connected to PostgreSQL successfully!")
        conn.close()
    except Exception as error:
        print("Database connection failed:", error)