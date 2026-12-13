import sqlite3
from pathlib import Path
from datetime import datetime
from .models import SalinityReading, ECType, ProvenanceTag

class DatabaseManager:
    def __init__(self, db_path: str = "data/oasisguard.db"):
        self.path = Path(db_path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(self.path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._init_db()

    def _init_db(self):
        with self.conn:
            # Enhanced farms table (matching v0.2 but adding new fields)
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS farms (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    latitude REAL,
                    longitude REAL,
                    area_m2 REAL,
                    irrigation_method TEXT,
                    irrigation_efficiency REAL,
                    is_demo INTEGER DEFAULT 0
                )
            """)
            # NEW: Readings table
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS salinity_readings (
                    reading_id TEXT PRIMARY KEY,
                    farm_id TEXT,
                    timestamp TEXT,
                    ec_value_ds_m REAL,
                    ec_type TEXT,
                    depth_cm REAL,
                    provenance TEXT,
                    is_simulated INTEGER,
                    FOREIGN KEY(farm_id) REFERENCES farms(id)
                )
            """)
            # NEW: Irrigation events
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS irrigation_events (
                    event_id TEXT PRIMARY KEY,
                    farm_id TEXT,
                    timestamp TEXT,
                    volume_liters REAL,
                    ecw_ds_m REAL,
                    provenance TEXT,
                    FOREIGN KEY(farm_id) REFERENCES farms(id)
                )
            """)

    def add_reading(self, reading: SalinityReading):
        with self.conn:
            self.conn.execute("""
                INSERT INTO salinity_readings (
                    reading_id, farm_id, timestamp, ec_value_ds_m, ec_type, depth_cm, provenance, is_simulated
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                reading.reading_id, reading.farm_id, reading.timestamp.isoformat(),
                reading.ec_value_ds_m, reading.ec_type.value, reading.depth_cm,
                reading.provenance.value, int(reading.is_simulated)
            ))

    def get_readings(self, farm_id: str) -> list[SalinityReading]:
        cursor = self.conn.execute("SELECT * FROM salinity_readings WHERE farm_id = ? ORDER BY timestamp DESC", (farm_id,))
        rows = cursor.fetchall()
        readings = []
        for r in rows:
            readings.append(SalinityReading(
                reading_id=r['reading_id'],
                farm_id=r['farm_id'],
                timestamp=datetime.fromisoformat(r['timestamp']),
                ec_value_ds_m=r['ec_value_ds_m'],
                ec_type=ECType(r['ec_type']),
                depth_cm=r['depth_cm'],
                provenance=ProvenanceTag(r['provenance']),
                is_simulated=bool(r['is_simulated'])
            ))
        return readings
