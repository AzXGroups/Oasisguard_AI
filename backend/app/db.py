"""SQLite farm records, with a repository boundary for a later Supabase implementation.

Analyses are not stored. A calculated scenario must not become a measurement row.
Sensor readings are not stored in this milestone.
"""

from datetime import datetime, timezone
import sqlite3
import uuid
from pathlib import Path
from typing import Protocol

from app.schemas import FarmCreate, FarmUpdate, Origin

DEMO_FARM_ID = "demo-al-dhafra"


class FarmRepository(Protocol):
    def list_farms(self, owner_session_id: str | None = None) -> list[dict]: ...

    def get_farm(self, farm_id: str) -> dict | None: ...

    def get_farm_owner(self, farm_id: str) -> str | None: ...

    def create_farm(self, payload: FarmCreate, owner_session_id: str = "") -> dict: ...

    def update_farm(self, farm_id: str, payload: FarmUpdate) -> dict | None: ...

    def delete_farm(self, farm_id: str) -> bool: ...


def _row_to_farm(row: sqlite3.Row) -> dict:
    keys = row.keys()
    return {
        "id": row["id"],
        "name": row["name"],
        "notes": row["notes"],
        "area_m2": row["area_m2"],
        "tree_count": row["tree_count"] if "tree_count" in keys else None,
        "latitude": row["latitude"],
        "longitude": row["longitude"],
        "origin": row["origin"],
        "ece_alert_ds_m": row["ece_alert_ds_m"],
        "ecw_alert_ds_m": row["ecw_alert_ds_m"],
        "caution_on_ece_increase": bool(row["caution_on_ece_increase"]),
        "preferred_kc": row["preferred_kc"],
        "preferred_efficiency_percent": row["preferred_efficiency_percent"],
        "irrigation_method": row["irrigation_method"] if "irrigation_method" in keys else None,
        "baseline_daily_liters": row["baseline_daily_liters"] if "baseline_daily_liters" in keys else None,
        "created_at": row["created_at"],
        "coordinate_note": (
            "Illustrative pin for the Al Dhafra region. Not a surveyed farm boundary."
            if row["id"] == DEMO_FARM_ID
            else None
        ),
    }


class SqliteFarmRepository:
    """SQLite implementation of FarmRepository."""

    def __init__(self, path: Path) -> None:
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        self._connection = sqlite3.connect(path, check_same_thread=False)
        self._connection.row_factory = sqlite3.Row
        self._connection.execute("PRAGMA foreign_keys = ON")

    def migrate(self) -> None:
        self._connection.execute(
            """
            CREATE TABLE IF NOT EXISTS farms (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                notes TEXT NOT NULL DEFAULT '',
                area_m2 REAL NOT NULL,
                tree_count INTEGER,
                latitude REAL,
                longitude REAL,
                origin TEXT NOT NULL,
                ece_alert_ds_m REAL NOT NULL,
                ecw_alert_ds_m REAL,
                caution_on_ece_increase INTEGER NOT NULL DEFAULT 1,
                preferred_kc REAL,
                preferred_efficiency_percent REAL,
                irrigation_method TEXT,
                baseline_daily_liters REAL,
                owner_session_id TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL
            )
            """
        )
        existing_cols = {
            row["name"]
            for row in self._connection.execute("PRAGMA table_info(farms)").fetchall()
        }
        migrations = {
            "tree_count": "INTEGER",
            "irrigation_method": "TEXT",
            "baseline_daily_liters": "REAL",
            "owner_session_id": "TEXT NOT NULL DEFAULT ''",
        }
        for col, col_type in migrations.items():
            if col not in existing_cols:
                self._connection.execute(f"ALTER TABLE farms ADD COLUMN {col} {col_type}")
        self._connection.commit()

    def seed_demo_if_empty(self) -> None:
        count = self._connection.execute("SELECT COUNT(*) AS n FROM farms").fetchone()["n"]
        if count:
            return
        self._connection.execute(
            """
            INSERT INTO farms (
                id, name, notes, area_m2, tree_count, latitude, longitude, origin,
                ece_alert_ds_m, ecw_alert_ds_m, caution_on_ece_increase,
                preferred_kc, preferred_efficiency_percent, irrigation_method,
                baseline_daily_liters, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                DEMO_FARM_ID,
                "Demonstration block (synthetic)",
                "Seeded so the interface has a labeled example farm. Not a real holding in Al Dhafra. "
                "The ECe alert of 5 dS/m is an example setting, not a date-palm standard. "
                "Preferred Kc is unset because this service does not assign a crop coefficient.",
                1000.0,
                50,
                23.652,
                53.706,
                Origin.synthetic_demonstration.value,
                5.0,
                None,
                1,
                None,
                None,
                "drip",
                8000.0,
                datetime.now(timezone.utc).isoformat(),
            ),
        )
        self._connection.commit()

    def list_farms(self, owner_session_id: str | None = None) -> list[dict]:
        if owner_session_id is None:
            rows = self._connection.execute("SELECT * FROM farms ORDER BY created_at, name").fetchall()
        elif owner_session_id:
            rows = self._connection.execute(
                "SELECT * FROM farms WHERE id = ? OR owner_session_id = ? ORDER BY created_at, name",
                (DEMO_FARM_ID, owner_session_id),
            ).fetchall()
        else:
            rows = self._connection.execute(
                "SELECT * FROM farms WHERE id = ? ORDER BY created_at, name",
                (DEMO_FARM_ID,),
            ).fetchall()
        return [_row_to_farm(row) for row in rows]

    def get_farm(self, farm_id: str) -> dict | None:
        row = self._connection.execute("SELECT * FROM farms WHERE id = ?", (farm_id,)).fetchone()
        return _row_to_farm(row) if row else None

    def get_farm_owner(self, farm_id: str) -> str | None:
        row = self._connection.execute(
            "SELECT owner_session_id FROM farms WHERE id = ?", (farm_id,)
        ).fetchone()
        if row is None:
            return None
        return str(row["owner_session_id"] or "")

    def create_farm(self, payload: FarmCreate, owner_session_id: str = "") -> dict:
        farm_id = str(uuid.uuid4())
        self._connection.execute(
            """
            INSERT INTO farms (
                id, name, notes, area_m2, tree_count, latitude, longitude, origin,
                ece_alert_ds_m, ecw_alert_ds_m, caution_on_ece_increase,
                preferred_kc, preferred_efficiency_percent, irrigation_method,
                baseline_daily_liters, owner_session_id, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                farm_id,
                payload.name.strip(),
                payload.notes.strip(),
                payload.area_m2,
                payload.tree_count,
                payload.latitude,
                payload.longitude,
                payload.origin.value,
                payload.ece_alert_ds_m,
                payload.ecw_alert_ds_m,
                int(payload.caution_on_ece_increase),
                payload.preferred_kc,
                payload.preferred_efficiency_percent,
                payload.irrigation_method.value if payload.irrigation_method is not None else None,
                payload.baseline_daily_liters,
                owner_session_id,
                datetime.now(timezone.utc).isoformat(),
            ),
        )
        self._connection.commit()
        farm = self.get_farm(farm_id)
        if farm is None:
            raise RuntimeError("Farm insert did not persist.")
        return farm

    def update_farm(self, farm_id: str, payload: FarmUpdate) -> dict | None:
        current = self.get_farm(farm_id)
        if current is None:
            return None
        latitude = current["latitude"]
        longitude = current["longitude"]
        if payload.clear_coordinates:
            latitude = None
            longitude = None
        elif payload.latitude is not None or payload.longitude is not None:
            latitude = payload.latitude if payload.latitude is not None else current["latitude"]
            longitude = payload.longitude if payload.longitude is not None else current["longitude"]
            if (latitude is None) ^ (longitude is None):
                raise ValueError("Latitude and longitude must be supplied together.")
        ecw_alert = None if payload.clear_ecw_alert else (
            payload.ecw_alert_ds_m if payload.ecw_alert_ds_m is not None else current["ecw_alert_ds_m"]
        )
        self._connection.execute(
            """
            UPDATE farms SET
                name = ?, notes = ?, area_m2 = ?, tree_count = ?, latitude = ?, longitude = ?,
                origin = ?, ece_alert_ds_m = ?, ecw_alert_ds_m = ?,
                caution_on_ece_increase = ?, preferred_kc = ?, preferred_efficiency_percent = ?,
                irrigation_method = ?, baseline_daily_liters = ?
            WHERE id = ?
            """,
            (
                payload.name.strip() if payload.name is not None else current["name"],
                payload.notes.strip() if payload.notes is not None else current["notes"],
                payload.area_m2 if payload.area_m2 is not None else current["area_m2"],
                payload.tree_count if payload.tree_count is not None else current["tree_count"],
                latitude,
                longitude,
                payload.origin.value if payload.origin is not None else current["origin"],
                payload.ece_alert_ds_m if payload.ece_alert_ds_m is not None else current["ece_alert_ds_m"],
                ecw_alert,
                int(payload.caution_on_ece_increase)
                if payload.caution_on_ece_increase is not None
                else int(current["caution_on_ece_increase"]),
                payload.preferred_kc if payload.preferred_kc is not None else current["preferred_kc"],
                payload.preferred_efficiency_percent
                if payload.preferred_efficiency_percent is not None
                else current["preferred_efficiency_percent"],
                payload.irrigation_method.value
                if payload.irrigation_method is not None
                else current["irrigation_method"],
                payload.baseline_daily_liters
                if payload.baseline_daily_liters is not None
                else current["baseline_daily_liters"],
                farm_id,
            ),
        )
        self._connection.commit()
        return self.get_farm(farm_id)

    def delete_farm(self, farm_id: str) -> bool:
        if farm_id == DEMO_FARM_ID:
            raise ValueError("The seeded demonstration farm cannot be deleted.")
        cursor = self._connection.execute("DELETE FROM farms WHERE id = ?", (farm_id,))
        self._connection.commit()
        return cursor.rowcount > 0

    def close(self) -> None:
        self._connection.close()
