"""SQLite persistence layer for CivicPulse."""
import json
import sqlite3
from pathlib import Path
from typing import Optional

from .config import DATABASE_PATH, DEPARTMENT_MAP
from .utils import json_dumps, utc_now_iso

SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS departments (
    id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL UNIQUE, description TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS complaints (
    id INTEGER PRIMARY KEY AUTOINCREMENT, complaint_id TEXT NOT NULL UNIQUE, name TEXT NOT NULL, email TEXT NOT NULL,
    city TEXT NOT NULL DEFAULT 'Not specified', place_type TEXT NOT NULL DEFAULT 'Public Area', place_name TEXT NOT NULL DEFAULT '',
    location TEXT NOT NULL, description TEXT NOT NULL, affected_people INTEGER NOT NULL DEFAULT 0, category TEXT NOT NULL,
    match_score INTEGER NOT NULL DEFAULT 0, severity TEXT NOT NULL, severity_score INTEGER NOT NULL DEFAULT 0,
    priority TEXT NOT NULL, priority_score INTEGER NOT NULL DEFAULT 0, urgency TEXT NOT NULL, urgency_score INTEGER NOT NULL DEFAULT 0,
    department TEXT NOT NULL, extracted_location TEXT NOT NULL, duration_days INTEGER NOT NULL DEFAULT 0,
    summary TEXT NOT NULL, analysis_json TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'Open', created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS incidents (
    id INTEGER PRIMARY KEY AUTOINCREMENT, incident_id TEXT NOT NULL UNIQUE, title TEXT NOT NULL, category TEXT NOT NULL,
    city TEXT NOT NULL DEFAULT 'Not specified', place_type TEXT NOT NULL DEFAULT 'Public Area', location TEXT NOT NULL,
    complaint_count INTEGER NOT NULL DEFAULT 0, priority TEXT NOT NULL, trend TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'Active',
    first_reported TEXT NOT NULL, latest_report TEXT NOT NULL, complaint_ids_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS incident_complaints (
    incident_id INTEGER NOT NULL REFERENCES incidents(id) ON DELETE CASCADE, complaint_id INTEGER NOT NULL REFERENCES complaints(id) ON DELETE CASCADE,
    PRIMARY KEY (incident_id, complaint_id)
);
CREATE TABLE IF NOT EXISTS warnings (
    id INTEGER PRIMARY KEY AUTOINCREMENT, warning_type TEXT NOT NULL, issue TEXT NOT NULL, city TEXT NOT NULL DEFAULT 'Not specified',
    location TEXT NOT NULL, normal_average REAL NOT NULL, current_count INTEGER NOT NULL, growth_percent REAL NOT NULL, risk TEXT NOT NULL,
    reason TEXT NOT NULL, created_at TEXT NOT NULL, UNIQUE(warning_type, issue, city, location)
);
"""

INDEXES = """
CREATE INDEX IF NOT EXISTS idx_complaints_created ON complaints(created_at);
CREATE INDEX IF NOT EXISTS idx_complaints_context ON complaints(city, place_type, extracted_location);
CREATE INDEX IF NOT EXISTS idx_complaints_priority ON complaints(priority);
CREATE INDEX IF NOT EXISTS idx_incidents_status ON incidents(status);
"""

class Database:
    def __init__(self, path: Path = DATABASE_PATH):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def initialize(self) -> None:
        with self.connect() as connection:
            connection.executescript(SCHEMA)
            self._migrate_old_complaints(connection)
            self._migrate_old_incidents(connection)
            self._migrate_old_warnings(connection)
            connection.executescript(INDEXES)
            for department in DEPARTMENT_MAP.values():
                connection.execute("INSERT OR IGNORE INTO departments(name, description) VALUES (?, ?)", (department, "Recommended operational owner"))

    @staticmethod
    def _columns(connection: sqlite3.Connection, table: str) -> set[str]:
        return {row[1] for row in connection.execute(f"PRAGMA table_info({table})")}

    def _migrate_old_complaints(self, connection: sqlite3.Connection) -> None:
        columns = self._columns(connection, "complaints")
        additions = {"city": "TEXT NOT NULL DEFAULT 'Not specified'", "place_type": "TEXT NOT NULL DEFAULT 'Public Area'", "place_name": "TEXT NOT NULL DEFAULT ''"}
        for name, definition in additions.items():
            if name not in columns:
                connection.execute(f"ALTER TABLE complaints ADD COLUMN {name} {definition}")

    def _migrate_old_incidents(self, connection: sqlite3.Connection) -> None:
        columns = self._columns(connection, "incidents")
        additions = {"city": "TEXT NOT NULL DEFAULT 'Not specified'", "place_type": "TEXT NOT NULL DEFAULT 'Public Area'"}
        for name, definition in additions.items():
            if name not in columns:
                connection.execute(f"ALTER TABLE incidents ADD COLUMN {name} {definition}")

    def _migrate_old_warnings(self, connection: sqlite3.Connection) -> None:
        columns = self._columns(connection, "warnings")
        if "city" not in columns:
            connection.execute("ALTER TABLE warnings ADD COLUMN city TEXT NOT NULL DEFAULT 'Not specified'")

    def reset(self) -> None:
        """Clear records without unlinking the SQLite file, which avoids Windows lock failures."""
        self.initialize()
        with self.connect() as connection:
            connection.execute("DELETE FROM incident_complaints")
            connection.execute("DELETE FROM incidents")
            connection.execute("DELETE FROM warnings")
            connection.execute("DELETE FROM complaints")

    def count(self, table: str) -> int:
        if table not in {"complaints", "incidents", "warnings", "departments"}:
            raise ValueError("Unsupported table")
        with self.connect() as connection:
            return int(connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])

    def insert_complaint(self, record: dict) -> str:
        query = """INSERT INTO complaints(complaint_id,name,email,city,place_type,place_name,location,description,affected_people,category,match_score,severity,severity_score,priority,priority_score,urgency,urgency_score,department,extracted_location,duration_days,summary,analysis_json,status,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)"""
        values = (record["complaint_id"], record["name"], record["email"], record["city"], record["place_type"], record["place_name"], record["location"], record["description"], record["affected_people"], record["category"], record["match_score"], record["severity"], record["severity_score"], record["priority"], record["priority_score"], record["urgency"], record["urgency_score"], record["department"], record["extracted_location"], record["duration_days"], record["summary"], json_dumps(record["analysis"]), record.get("status", "Open"), record["created_at"], record["updated_at"])
        with self.connect() as connection:
            connection.execute(query, values)
        return record["complaint_id"]

    def update_analysis(self, complaint_id: str, analysis: dict) -> None:
        query = """UPDATE complaints SET category=?,match_score=?,severity=?,severity_score=?,priority=?,priority_score=?,urgency=?,urgency_score=?,department=?,extracted_location=?,duration_days=?,summary=?,analysis_json=?,updated_at=? WHERE complaint_id=?"""
        values = (analysis["category"], analysis["match_score"], analysis["severity"]["level"], analysis["severity"]["score"], analysis["priority"]["level"], analysis["priority"]["score"], analysis["urgency"]["level"], analysis["urgency"]["score"], analysis["department"], analysis["extracted"]["location"], analysis["extracted"]["duration_days"], analysis["summary"], json_dumps(analysis), utc_now_iso(), complaint_id)
        with self.connect() as connection:
            connection.execute(query, values)

    @staticmethod
    def _dict(row: sqlite3.Row) -> dict:
        item = dict(row)
        if item.get("analysis_json"):
            item["analysis"] = json.loads(item["analysis_json"])
        return item

    def get_complaint(self, complaint_id: str) -> Optional[dict]:
        with self.connect() as connection:
            row = connection.execute("SELECT * FROM complaints WHERE complaint_id=?", (complaint_id,)).fetchone()
        return self._dict(row) if row else None

    def list_complaints(self, limit: int = 100, offset: int = 0, city: str = "", place_type: str = "", priority: str = "") -> list[dict]:
        conditions, values = [], []
        for column, value in (("city", city), ("place_type", place_type), ("priority", priority)):
            if value:
                conditions.append(f"{column}=?"); values.append(value)
        where = (" WHERE " + " AND ".join(conditions)) if conditions else ""
        query = "SELECT * FROM complaints" + where + " ORDER BY datetime(created_at) DESC, id DESC LIMIT ? OFFSET ?"
        values.extend([limit, offset])
        with self.connect() as connection:
            rows = connection.execute(query, values).fetchall()
        return [self._dict(row) for row in rows]

    def all_complaints(self, city: str = "") -> list[dict]:
        with self.connect() as connection:
            if city:
                rows = connection.execute("SELECT * FROM complaints WHERE city=? ORDER BY datetime(created_at), id", (city,)).fetchall()
            else:
                rows = connection.execute("SELECT * FROM complaints ORDER BY datetime(created_at), id").fetchall()
        return [self._dict(row) for row in rows]

    def replace_incidents(self, incidents: list[dict]) -> None:
        with self.connect() as connection:
            connection.execute("DELETE FROM incident_complaints")
            connection.execute("DELETE FROM incidents")
            for incident in incidents:
                cursor = connection.execute("""INSERT INTO incidents(incident_id,title,category,city,place_type,location,complaint_count,priority,trend,status,first_reported,latest_report,complaint_ids_json) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""", (incident["incident_id"], incident["title"], incident["category"], incident["city"], incident["place_type"], incident["location"], incident["complaint_count"], incident["priority"], incident["trend"], incident["status"], incident["first_reported"], incident["latest_report"], json_dumps(incident["complaint_ids"])))
                for complaint_id in incident["complaint_ids"]:
                    row = connection.execute("SELECT id FROM complaints WHERE complaint_id=?", (complaint_id,)).fetchone()
                    if row:
                        connection.execute("INSERT INTO incident_complaints(incident_id,complaint_id) VALUES(?,?)", (cursor.lastrowid, row[0]))

    def list_incidents(self, active_only: bool = False, city: str = "") -> list[dict]:
        conditions, values = [], []
        if active_only: conditions.append("status='Active'")
        if city: conditions.append("city=?"); values.append(city)
        where = (" WHERE " + " AND ".join(conditions)) if conditions else ""
        with self.connect() as connection:
            rows = connection.execute("SELECT * FROM incidents" + where + " ORDER BY complaint_count DESC, incident_id", values).fetchall()
        result = []
        for row in rows:
            item = dict(row); item["complaint_ids"] = json.loads(item.pop("complaint_ids_json")); result.append(item)
        return result

    def replace_warnings(self, warnings: list[dict]) -> None:
        with self.connect() as connection:
            connection.execute("DELETE FROM warnings")
            for warning in warnings:
                connection.execute("""INSERT INTO warnings(warning_type,issue,city,location,normal_average,current_count,growth_percent,risk,reason,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)""", (warning["warning_type"], warning["issue"], warning["city"], warning["location"], warning["normal_average"], warning["current_count"], warning["growth_percent"], warning["risk"], warning["reason"], warning["created_at"]))

    def list_warnings(self, city: str = "") -> list[dict]:
        with self.connect() as connection:
            if city:
                rows = connection.execute("SELECT * FROM warnings WHERE city=? ORDER BY growth_percent DESC, id", (city,)).fetchall()
            else:
                rows = connection.execute("SELECT * FROM warnings ORDER BY growth_percent DESC, id").fetchall()
        return [dict(row) for row in rows]
