"""Save what the analyst decided for each ticket, using SQLite."""
import sqlite3
from contextlib import closing

import pandas as pd

SCHEMA = """
CREATE TABLE IF NOT EXISTS decisions (
    ticket_id TEXT PRIMARY KEY,
    description TEXT NOT NULL,
    suggested_category TEXT NOT NULL,
    final_category TEXT NOT NULL,
    suggested_priority TEXT NOT NULL,
    final_priority TEXT NOT NULL,
    decided_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
)
"""


class Store:
    def __init__(self, path):
        self.path = path
        with closing(sqlite3.connect(path)) as db, db:
            db.execute(SCHEMA)

    def save(self, ticket_id, description, suggestion, category, priority):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute(
                "INSERT OR REPLACE INTO decisions (ticket_id, description, suggested_category,"
                " final_category, suggested_priority, final_priority) VALUES (?, ?, ?, ?, ?, ?)",
                (ticket_id, description, suggestion["category"], category,
                 suggestion["priority"], priority),
            )

    def all(self):
        with closing(sqlite3.connect(self.path)) as db:
            return pd.read_sql_query("SELECT * FROM decisions ORDER BY decided_at, ticket_id", db)


def agreement(decisions):
    """Share of decisions where the analyst kept the suggestion."""
    if decisions.empty:
        return None
    return {
        "count": len(decisions),
        "category": float((decisions["suggested_category"] == decisions["final_category"]).mean()),
        "priority": float((decisions["suggested_priority"] == decisions["final_priority"]).mean()),
    }
