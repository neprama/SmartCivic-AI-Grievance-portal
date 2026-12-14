"""
Persistent SQLite & Local File Storage for SmartCivic AI Complaints and Photos.
Survives backend restarts and records Open (Still Stands) <-> Fixed (Resolved) audit history.
"""

import os
import re
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any, Dict, Iterator, List, Optional, Tuple
from PIL import Image

from smartcivic.context.geo_enrichment import haversine_distance_meters


VALID_STATUSES = ("OPEN", "FIXED")
DUPLICATE_RADIUS_METERS = 100.0

_GENERIC_TITLES = {
    "new civic grievance",
    "municipal grievance report",
    "citizen report",
}


def _normalize_spot_text(value: str) -> str:
    """Normalizes a location/landmark string for reliable duplicate matching."""
    cleaned = re.sub(r"[^a-z0-9]+", " ", (value or "").lower()).strip()
    if cleaned.startswith("citizen report "):
        return ""
    return "" if cleaned in _GENERIC_TITLES else cleaned


def utc_now_iso() -> str:
    """Returns current UTC ISO-8601 timestamp rounded to seconds."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class ComplaintStore:
    """Thread-safe SQLite repository and image file store for municipal grievances."""

    def __init__(self, root_dir: str, db_path: Optional[str] = None, uploads_dir: Optional[str] = None):
        self.root_dir = root_dir
        self.db_path = db_path or os.path.join(root_dir, "data", "smartcivic.db")
        self.uploads_dir = uploads_dir or os.path.join(root_dir, "data", "uploads")
        self._lock = threading.RLock()

        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        os.makedirs(self.uploads_dir, exist_ok=True)
        self.init_db()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def init_db(self) -> None:
        """Creates complaints and status_history tables if they do not exist."""
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS complaints (
                    complaint_id TEXT PRIMARY KEY,
                    title TEXT,
                    description TEXT DEFAULT '',
                    ward TEXT NOT NULL,
                    junction_name TEXT,
                    latitude REAL,
                    longitude REAL,
                    defect_class TEXT NOT NULL,
                    defect_label TEXT,
                    defect_severity REAL,
                    surface_area_pct REAL,
                    nearest_hospital TEXT,
                    dist_hospital_m REAL,
                    nearest_school TEXT,
                    dist_school_m REAL,
                    nearest_transit TEXT,
                    dist_transit_m REAL,
                    p_critical REAL,
                    road_type TEXT,
                    is_peak_hour INTEGER,
                    traffic_density_score REAL,
                    weather_condition TEXT,
                    weather_risk_score REAL,
                    days_open INTEGER DEFAULT 1,
                    upvotes INTEGER DEFAULT 1,
                    report_count INTEGER NOT NULL DEFAULT 1,
                    complaint_velocity_score REAL,
                    inherent_hazard REAL,
                    crew_type TEXT,
                    sensor_sound_db REAL,
                    sensor_humidity REAL,
                    sensor_no2 REAL,
                    sensor_co REAL DEFAULT 0.0,
                    cipi_score REAL,
                    priority_tier TEXT,
                    status TEXT NOT NULL DEFAULT 'OPEN',
                    image_path TEXT,
                    annotated_image_path TEXT,
                    has_real_photo INTEGER DEFAULT 0,
                    photo_flag TEXT NOT NULL DEFAULT 'NONE',
                    photo_authenticity_score INTEGER DEFAULT 100,
                    photo_flag_reason TEXT DEFAULT '',
                    officer_notes TEXT DEFAULT '',
                    submitted_by_user_id TEXT,
                    submitted_by_name TEXT DEFAULT '',
                    submitted_by_email TEXT DEFAULT '',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    dispatched_at TEXT,
                    resolved_at TEXT
                )
                """
            )
            # Migrate existing DBs safely if columns were added after initial seed
            existing_cols = {r["name"] for r in conn.execute("PRAGMA table_info(complaints)").fetchall()}
            for col_name, col_def in (
                ("submitted_by_user_id", "TEXT"),
                ("submitted_by_name", "TEXT DEFAULT ''"),
                ("submitted_by_email", "TEXT DEFAULT ''"),
                ("report_count", "INTEGER NOT NULL DEFAULT 1"),
                ("photo_flag", "TEXT NOT NULL DEFAULT 'NONE'"),
                ("photo_authenticity_score", "INTEGER DEFAULT 100"),
                ("photo_flag_reason", "TEXT DEFAULT ''"),
            ):
                if col_name not in existing_cols:
                    conn.execute(f"ALTER TABLE complaints ADD COLUMN {col_name} {col_def}")

            # Normalize any legacy intermediate status rows into active OPEN status
            conn.execute("UPDATE complaints SET status = 'OPEN' WHERE status = 'CREW_SENT'")

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS status_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    complaint_id TEXT NOT NULL,
                    status TEXT NOT NULL,
                    notes TEXT DEFAULT '',
                    updated_by TEXT DEFAULT 'System',
                    timestamp TEXT NOT NULL,
                    FOREIGN KEY (complaint_id) REFERENCES complaints(complaint_id)
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    email TEXT NOT NULL UNIQUE,
                    phone TEXT DEFAULT '',
                    ward TEXT DEFAULT '',
                    password_hash TEXT NOT NULL,
                    role TEXT NOT NULL DEFAULT 'citizen',
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def seed_if_empty(self, generator_fn) -> int:
        """Seeds initial baseline records only when the complaints table is empty."""
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT COUNT(*) AS cnt FROM complaints").fetchone()
            if row["cnt"] > 0:
                return 0

            df = generator_fn(num_records=120, seed=101)
            now = utc_now_iso()
            records = df.to_dict(orient="records")

            for rec in records:
                self._insert_complaint_row(
                    conn,
                    {
                        **rec,
                        "title": rec.get("title") or f"{rec.get('defect_label', 'Civic Defect')} near {rec.get('junction_name', rec.get('ward'))}",
                        "description": rec.get("description") or "",
                        "status": "OPEN",
                        "has_real_photo": 0,
                        "officer_notes": "",
                        "created_at": now,
                        "updated_at": now,
                    },
                    history_note="Complaint ingested from Pune Smart City IoT telemetry & citizen feed.",
                    updated_by="SmartCivic Ingestion Engine",
                )
            conn.commit()
            return len(records)

    def _insert_complaint_row(
        self,
        conn: sqlite3.Connection,
        data: Dict[str, Any],
        history_note: str,
        updated_by: str,
    ) -> None:
        now = data.get("created_at") or utc_now_iso()
        status = data.get("status", "OPEN")
        if status not in VALID_STATUSES:
            status = "OPEN"

        conn.execute(
            """
            INSERT INTO complaints (
                complaint_id, title, description, ward, junction_name, latitude, longitude,
                defect_class, defect_label, defect_severity, surface_area_pct,
                nearest_hospital, dist_hospital_m, nearest_school, dist_school_m,
                nearest_transit, dist_transit_m, p_critical, road_type, is_peak_hour,
                traffic_density_score, weather_condition, weather_risk_score,
                days_open, upvotes, report_count, complaint_velocity_score, inherent_hazard, crew_type,
                sensor_sound_db, sensor_humidity, sensor_no2, sensor_co,
                cipi_score, priority_tier, status, image_path, annotated_image_path,
                has_real_photo, photo_flag, photo_authenticity_score, photo_flag_reason,
                officer_notes, submitted_by_user_id, submitted_by_name, submitted_by_email,
                created_at, updated_at, dispatched_at, resolved_at
            ) VALUES (
                :complaint_id, :title, :description, :ward, :junction_name, :latitude, :longitude,
                :defect_class, :defect_label, :defect_severity, :surface_area_pct,
                :nearest_hospital, :dist_hospital_m, :nearest_school, :dist_school_m,
                :nearest_transit, :dist_transit_m, :p_critical, :road_type, :is_peak_hour,
                :traffic_density_score, :weather_condition, :weather_risk_score,
                :days_open, :upvotes, :report_count, :complaint_velocity_score, :inherent_hazard, :crew_type,
                :sensor_sound_db, :sensor_humidity, :sensor_no2, :sensor_co,
                :cipi_score, :priority_tier, :status, :image_path, :annotated_image_path,
                :has_real_photo, :photo_flag, :photo_authenticity_score, :photo_flag_reason,
                :officer_notes, :submitted_by_user_id, :submitted_by_name, :submitted_by_email,
                :created_at, :updated_at, :dispatched_at, :resolved_at
            )
            """,
            {
                "complaint_id": data["complaint_id"],
                "title": data.get("title", ""),
                "description": data.get("description", ""),
                "ward": data["ward"],
                "junction_name": data.get("junction_name", ""),
                "latitude": float(data.get("latitude", 18.5204)),
                "longitude": float(data.get("longitude", 73.8567)),
                "defect_class": data["defect_class"],
                "defect_label": data.get("defect_label", ""),
                "defect_severity": float(data.get("defect_severity", 0.5)),
                "surface_area_pct": float(data.get("surface_area_pct", 0.0)),
                "nearest_hospital": data.get("nearest_hospital", ""),
                "dist_hospital_m": float(data.get("dist_hospital_m", 0.0)),
                "nearest_school": data.get("nearest_school", ""),
                "dist_school_m": float(data.get("dist_school_m", 0.0)),
                "nearest_transit": data.get("nearest_transit", ""),
                "dist_transit_m": float(data.get("dist_transit_m", 0.0)),
                "p_critical": float(data.get("p_critical", 0.0)),
                "road_type": data.get("road_type", "arterial"),
                "is_peak_hour": int(data.get("is_peak_hour", 0)),
                "traffic_density_score": float(data.get("traffic_density_score", 0.5)),
                "weather_condition": data.get("weather_condition", "clear_dry"),
                "weather_risk_score": float(data.get("weather_risk_score", 0.1)),
                "days_open": int(data.get("days_open", 1)),
                "upvotes": int(data.get("upvotes", 1)),
                "report_count": int(data.get("report_count", 1)),
                "complaint_velocity_score": float(data.get("complaint_velocity_score", 0.1)),
                "inherent_hazard": float(data.get("inherent_hazard", 0.5)),
                "crew_type": data.get("crew_type", ""),
                "sensor_sound_db": float(data.get("sensor_sound_db", 68.0)),
                "sensor_humidity": float(data.get("sensor_humidity", 60.0)),
                "sensor_no2": float(data.get("sensor_no2", 50.0)),
                "sensor_co": float(data.get("sensor_co", 0.0)),
                "cipi_score": float(data.get("cipi_score", 50.0)),
                "priority_tier": data.get("priority_tier", "MEDIUM"),
                "status": status,
                "image_path": data.get("image_path"),
                "annotated_image_path": data.get("annotated_image_path"),
                "has_real_photo": int(bool(data.get("has_real_photo", 0))),
                "photo_flag": data.get("photo_flag", "NONE"),
                "photo_authenticity_score": int(data.get("photo_authenticity_score", 100)),
                "photo_flag_reason": data.get("photo_flag_reason", ""),
                "officer_notes": data.get("officer_notes", ""),
                "submitted_by_user_id": str(data["submitted_by_user_id"]) if data.get("submitted_by_user_id") is not None else None,
                "submitted_by_name": data.get("submitted_by_name", ""),
                "submitted_by_email": data.get("submitted_by_email", ""),
                "created_at": now,
                "updated_at": data.get("updated_at") or now,
                "dispatched_at": data.get("dispatched_at"),
                "resolved_at": data.get("resolved_at"),
            },
        )
        conn.execute(
            """
            INSERT INTO status_history (complaint_id, status, notes, updated_by, timestamp)
            VALUES (?, ?, ?, ?, ?)
            """,
            (data["complaint_id"], status, history_note, updated_by, now),
        )

    def next_live_complaint_id(self) -> str:
        """Generates a sequential, collision-free live grievance ticket ID."""
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT complaint_id FROM complaints WHERE complaint_id LIKE 'PMC-LIVE-%'"
            ).fetchall()
            max_num = 0
            for r in rows:
                suffix = r["complaint_id"].replace("PMC-LIVE-", "")
                if suffix.isdigit():
                    max_num = max(max_num, int(suffix))
            return f"PMC-LIVE-{max_num + 1:04d}"

    def save_images(
        self,
        complaint_id: str,
        raw_image: Image.Image,
        annotated_image: Image.Image,
        is_real_upload: bool,
    ) -> Tuple[Optional[str], str]:
        """Saves raw uploaded photo (if real) and annotated CV output to disk."""
        raw_rel: Optional[str] = None
        if is_real_upload:
            raw_filename = f"{complaint_id}_raw.jpg"
            raw_abs = os.path.join(self.uploads_dir, raw_filename)
            raw_copy = raw_image.convert("RGB")
            raw_copy.thumbnail((1280, 1280))
            raw_copy.save(raw_abs, format="JPEG", quality=88)
            raw_rel = os.path.relpath(raw_abs, self.root_dir).replace("\\", "/")

        ann_filename = f"{complaint_id}_annotated.jpg"
        ann_abs = os.path.join(self.uploads_dir, ann_filename)
        ann_copy = annotated_image.convert("RGB")
        ann_copy.thumbnail((1280, 1280))
        ann_copy.save(ann_abs, format="JPEG", quality=88)
        ann_rel = os.path.relpath(ann_abs, self.root_dir).replace("\\", "/")

        return raw_rel, ann_rel

    def resolve_path(self, rel_or_abs: Optional[str]) -> Optional[str]:
        """Resolves a stored relative path against the repository root."""
        if not rel_or_abs:
            return None
        candidate = rel_or_abs if os.path.isabs(rel_or_abs) else os.path.join(self.root_dir, rel_or_abs)
        return candidate if os.path.exists(candidate) else None

    def create_complaint(self, complaint_data: Dict[str, Any]) -> Dict[str, Any]:
        """Persists a newly submitted grievance to SQLite."""
        now = utc_now_iso()
        payload = {
            **complaint_data,
            "status": "OPEN",
            "created_at": now,
            "updated_at": now,
        }
        with self._lock, self._connect() as conn:
            self._insert_complaint_row(
                conn,
                payload,
                history_note="Grievance submitted & prioritized by SmartCivic AI.",
                updated_by="Citizen / Ingestion Portal",
            )
            conn.commit()
        return self.get_complaint(payload["complaint_id"]) or payload

    def list_complaints(
        self,
        ward: Optional[str] = None,
        defect_class: Optional[str] = None,
        priority_tier: Optional[str] = None,
        status: Optional[str] = None,
        search: Optional[str] = None,
        limit: int = 200,
    ) -> List[Dict[str, Any]]:
        """Queries persisted complaints sorted by operational urgency and CIPI score."""
        clauses: List[str] = []
        params: List[Any] = []

        if ward and ward not in ("All", "All Wards"):
            clauses.append("ward = ?")
            params.append(ward)
        if defect_class and defect_class not in ("All", "All Defects"):
            clauses.append("defect_class = ?")
            params.append(defect_class)
        if priority_tier and priority_tier not in ("All", "All Tiers"):
            clauses.append("priority_tier = ?")
            params.append(priority_tier)
        if status and status not in ("All", "All Statuses"):
            clauses.append("status = ?")
            params.append(status.upper())
        if search:
            term = f"%{search.strip().lower()}%"
            clauses.append(
                "(LOWER(complaint_id) LIKE ? OR LOWER(ward) LIKE ? OR LOWER(defect_label) LIKE ? OR LOWER(junction_name) LIKE ? OR LOWER(title) LIKE ?)"
            )
            params.extend([term, term, term, term, term])

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        # Active issues first (OPEN / CREW_SENT before FIXED), then highest CIPI
        query = f"""
            SELECT * FROM complaints
            {where_sql}
            ORDER BY CASE WHEN status = 'FIXED' THEN 1 ELSE 0 END ASC, cipi_score DESC
            LIMIT ?
        """
        params.append(limit)

        with self._lock, self._connect() as conn:
            rows = conn.execute(query, params).fetchall()
            return [self._row_to_dict(r) for r in rows]

    def get_complaint(self, complaint_id: str) -> Optional[Dict[str, Any]]:
        """Fetches a single complaint by ID (case-insensitive) along with its status timeline."""
        cid = complaint_id.strip()
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM complaints WHERE UPPER(complaint_id) = UPPER(?)",
                (cid,),
            ).fetchone()
            if not row:
                return None

            history_rows = conn.execute(
                "SELECT status, notes, updated_by, timestamp FROM status_history WHERE complaint_id = ? ORDER BY id ASC",
                (row["complaint_id"],),
            ).fetchall()

            record = self._row_to_dict(row)
            record["status_history"] = [dict(h) for h in history_rows]
            return record

    def find_duplicate_complaint(
        self,
        ward: str,
        defect_class: str,
        latitude: float,
        longitude: float,
        title: str = "",
        has_explicit_coords: bool = False,
        radius_meters: float = DUPLICATE_RADIUS_METERS,
    ) -> Optional[Dict[str, Any]]:
        """
        Finds an active (OPEN or CREW_SENT) complaint of the same defect type at the same location.
        Matches by GPS proximity (within radius_meters) or matching landmark/title in the same ward.
        FIXED complaints are excluded so re-occurring defects open a fresh ticket.
        """
        norm_title = _normalize_spot_text(title)
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM complaints
                WHERE ward = ? AND defect_class = ? AND status != 'FIXED'
                ORDER BY created_at DESC
                """,
                (ward, defect_class),
            ).fetchall()

        best_gps_match: Optional[Tuple[float, Dict[str, Any]]] = None
        landmark_match: Optional[Dict[str, Any]] = None

        for row in rows:
            rec = self._row_to_dict(row)
            dist_m = haversine_distance_meters(
                latitude,
                longitude,
                float(rec["latitude"]),
                float(rec["longitude"]),
            )
            gps_threshold = radius_meters if has_explicit_coords else 40.0
            if dist_m <= gps_threshold:
                if best_gps_match is None or dist_m < best_gps_match[0]:
                    best_gps_match = (dist_m, rec)

            if landmark_match is None and len(norm_title) >= 5:
                rec_title = _normalize_spot_text(rec.get("title", ""))
                rec_junc = _normalize_spot_text(rec.get("junction_name", ""))
                if norm_title == rec_title or norm_title == rec_junc:
                    landmark_match = rec

        if best_gps_match is not None:
            return best_gps_match[1]
        return landmark_match

    def merge_duplicate_report(
        self,
        complaint_id: str,
        updates: Dict[str, Any],
        history_note: str,
        updated_by: str,
    ) -> Optional[Dict[str, Any]]:
        """Merges a duplicate report into an existing active complaint, boosting urgency."""
        now = utc_now_iso()
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM complaints WHERE complaint_id = ?",
                (complaint_id,),
            ).fetchone()
            if not row:
                return None

            conn.execute(
                """
                UPDATE complaints
                SET upvotes = ?,
                    report_count = ?,
                    complaint_velocity_score = ?,
                    defect_severity = ?,
                    surface_area_pct = ?,
                    cipi_score = ?,
                    priority_tier = ?,
                    image_path = ?,
                    annotated_image_path = ?,
                    has_real_photo = ?,
                    photo_flag = ?,
                    photo_authenticity_score = ?,
                    photo_flag_reason = ?,
                    updated_at = ?
                WHERE complaint_id = ?
                """,
                (
                    int(updates["upvotes"]),
                    int(updates["report_count"]),
                    float(updates["complaint_velocity_score"]),
                    float(updates["defect_severity"]),
                    float(updates["surface_area_pct"]),
                    float(updates["cipi_score"]),
                    updates["priority_tier"],
                    updates.get("image_path", row["image_path"]),
                    updates.get("annotated_image_path", row["annotated_image_path"]),
                    int(bool(updates.get("has_real_photo", row["has_real_photo"]))),
                    updates.get("photo_flag", row["photo_flag"]),
                    int(updates.get("photo_authenticity_score", row["photo_authenticity_score"])),
                    updates.get("photo_flag_reason", row["photo_flag_reason"]),
                    now,
                    complaint_id,
                ),
            )
            conn.execute(
                """
                INSERT INTO status_history (complaint_id, status, notes, updated_by, timestamp)
                VALUES (?, ?, ?, ?, ?)
                """,
                (complaint_id, row["status"], history_note, updated_by, now),
            )
            conn.commit()

        return self.get_complaint(complaint_id)

    def update_status(
        self,
        complaint_id: str,
        new_status: str,
        notes: str = "",
        updated_by: str = "Municipal Administrator",
    ) -> Optional[Dict[str, Any]]:
        """Transitions a complaint between OPEN (Still Stands) and FIXED (Resolved)."""
        normalized = new_status.strip().upper()
        if normalized not in VALID_STATUSES:
            raise ValueError(f"Invalid status '{new_status}'. Expected one of {VALID_STATUSES}.")

        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM complaints WHERE UPPER(complaint_id) = UPPER(?)",
                (complaint_id.strip(),),
            ).fetchone()
            if not row:
                return None

            exact_id = row["complaint_id"]
            now = utc_now_iso()
            resolved_at = row["resolved_at"]

            if normalized == "FIXED":
                resolved_at = now
                default_note = "Grievance verified as resolved and closed."
            else:  # OPEN
                resolved_at = None
                default_note = "Grievance confirmed active (still stands)."

            clean_notes = notes.strip() or default_note

            conn.execute(
                """
                UPDATE complaints
                SET status = ?, officer_notes = ?, updated_at = ?, resolved_at = ?
                WHERE complaint_id = ?
                """,
                (normalized, clean_notes, now, resolved_at, exact_id),
            )
            conn.execute(
                """
                INSERT INTO status_history (complaint_id, status, notes, updated_by, timestamp)
                VALUES (?, ?, ?, ?, ?)
                """,
                (exact_id, normalized, clean_notes, updated_by, now),
            )
            conn.commit()

        return self.get_complaint(exact_id)

    def _remove_file_if_exists(self, rel_or_abs: Optional[str]) -> None:
        abs_path = self.resolve_path(rel_or_abs)
        if abs_path and os.path.exists(abs_path):
            try:
                os.remove(abs_path)
            except OSError:
                pass

    def delete_complaint_photo(
        self,
        complaint_id: str,
        updated_by: str = "Municipal Administrator",
        reason: str = "Uploaded photo removed by Administrator (flagged as random/invalid).",
    ) -> Optional[Dict[str, Any]]:
        """Deletes stored photo files for a complaint while preserving the complaint record."""
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM complaints WHERE UPPER(complaint_id) = UPPER(?)",
                (complaint_id.strip(),),
            ).fetchone()
            if not row:
                return None

            exact_id = row["complaint_id"]
            self._remove_file_if_exists(row["image_path"])
            self._remove_file_if_exists(row["annotated_image_path"])

            now = utc_now_iso()
            conn.execute(
                """
                UPDATE complaints
                SET image_path = NULL,
                    annotated_image_path = NULL,
                    has_real_photo = 0,
                    photo_flag = 'NONE',
                    photo_authenticity_score = 0,
                    photo_flag_reason = ?,
                    updated_at = ?
                WHERE complaint_id = ?
                """,
                (reason, now, exact_id),
            )
            conn.execute(
                """
                INSERT INTO status_history (complaint_id, status, notes, updated_by, timestamp)
                VALUES (?, ?, ?, ?, ?)
                """,
                (exact_id, row["status"], reason, updated_by, now),
            )
            conn.commit()

        return self.get_complaint(exact_id)

    def delete_complaint(self, complaint_id: str) -> bool:
        """Permanently deletes a complaint, its audit history, and any saved photos."""
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT complaint_id, image_path, annotated_image_path FROM complaints WHERE UPPER(complaint_id) = UPPER(?)",
                (complaint_id.strip(),),
            ).fetchone()
            if not row:
                return False

            exact_id = row["complaint_id"]
            self._remove_file_if_exists(row["image_path"])
            self._remove_file_if_exists(row["annotated_image_path"])

            conn.execute("DELETE FROM status_history WHERE complaint_id = ?", (exact_id,))
            conn.execute("DELETE FROM complaints WHERE complaint_id = ?", (exact_id,))
            conn.commit()
            return True

    def get_kpis(self) -> Dict[str, Any]:
        """Computes live executive KPIs directly from persisted complaints and statuses."""
        with self._lock, self._connect() as conn:
            row = conn.execute(
                """
                SELECT
                    COUNT(*) AS total_grievances,
                    SUM(CASE WHEN status = 'OPEN' THEN 1 ELSE 0 END) AS open_count,
                    SUM(CASE WHEN status = 'FIXED' THEN 1 ELSE 0 END) AS fixed_count,
                    SUM(CASE WHEN status != 'FIXED' AND cipi_score >= 80 THEN 1 ELSE 0 END) AS critical_count,
                    SUM(CASE WHEN status != 'FIXED' AND cipi_score >= 65 AND cipi_score < 80 THEN 1 ELSE 0 END) AS high_count,
                    SUM(CASE WHEN status != 'FIXED' AND cipi_score >= 45 AND cipi_score < 65 THEN 1 ELSE 0 END) AS medium_count,
                    SUM(CASE WHEN status != 'FIXED' AND cipi_score < 45 THEN 1 ELSE 0 END) AS low_count,
                    AVG(CASE WHEN status != 'FIXED' THEN cipi_score END) AS active_avg_cipi,
                    AVG(cipi_score) AS overall_avg_cipi,
                    SUM(CASE WHEN status = 'FIXED' OR days_open <= 4 THEN 1 ELSE 0 END) AS sla_on_track,
                    SUM(CASE WHEN report_count > 1 THEN report_count - 1 ELSE 0 END) AS merged_reports_count,
                    SUM(CASE WHEN photo_flag = 'SUSPICIOUS' THEN 1 ELSE 0 END) AS suspicious_photos_count
                FROM complaints
                """
            ).fetchone()

        total = int(row["total_grievances"] or 0)
        open_cnt = int(row["open_count"] or 0)
        fixed_cnt = int(row["fixed_count"] or 0)
        active_cnt = open_cnt
        crit_cnt = int(row["critical_count"] or 0)
        high_cnt = int(row["high_count"] or 0)
        med_cnt = int(row["medium_count"] or 0)
        low_cnt = int(row["low_count"] or 0)
        avg_cipi = row["active_avg_cipi"] if row["active_avg_cipi"] is not None else (row["overall_avg_cipi"] or 0.0)
        sla_on_track = int(row["sla_on_track"] or 0)
        merged_cnt = int(row["merged_reports_count"] or 0)
        suspicious_cnt = int(row["suspicious_photos_count"] or 0)

        return {
            "total_grievances": total,
            "open_count": open_cnt,
            "fixed_count": fixed_cnt,
            "active_count": active_cnt,
            "critical_count": crit_cnt,
            "high_count": high_cnt,
            "medium_count": med_cnt,
            "low_count": low_cnt,
            "critical_pct": round((crit_cnt / active_cnt) * 100, 1) if active_cnt else 0.0,
            "average_cipi": round(float(avg_cipi), 1),
            "resolution_rate": round((fixed_cnt / total) * 100, 1) if total else 0.0,
            "sla_compliance_rate": round((sla_on_track / total) * 100, 1) if total else 100.0,
            "merged_reports_count": merged_cnt,
            "suspicious_photos_count": suspicious_cnt,
        }

    # ------------------------------------------------------------------
    # Citizen User Account Methods (Role is strictly fixed to 'citizen')
    # ------------------------------------------------------------------

    def ensure_demo_citizen(self, hash_fn) -> None:
        """Seeds a ready-to-use demo citizen account if no citizens exist yet."""
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT COUNT(*) AS cnt FROM users").fetchone()
            if row["cnt"] > 0:
                return
            conn.execute(
                """
                INSERT INTO users (name, email, phone, ward, password_hash, role, created_at)
                VALUES (?, ?, ?, ?, ?, 'citizen', ?)
                """,
                (
                    "Aarav Deshpande",
                    "citizen@pune.gov.in",
                    "9822001122",
                    "Shivajinagar - Ghole Road",
                    hash_fn("citizen123"),
                    utc_now_iso(),
                ),
            )
            conn.commit()

    def create_citizen_user(
        self,
        name: str,
        email: str,
        password_hash: str,
        phone: str = "",
        ward: str = "",
    ) -> Dict[str, Any]:
        """Creates a new citizen user account. Raises ValueError if email already exists."""
        clean_email = email.strip().lower()
        clean_name = name.strip()
        if not clean_name or not clean_email:
            raise ValueError("Name and email are required.")

        now = utc_now_iso()
        with self._lock, self._connect() as conn:
            existing = conn.execute(
                "SELECT id FROM users WHERE LOWER(email) = ?",
                (clean_email,),
            ).fetchone()
            if existing:
                raise ValueError("An account with this email already exists.")

            cur = conn.execute(
                """
                INSERT INTO users (name, email, phone, ward, password_hash, role, created_at)
                VALUES (?, ?, ?, ?, ?, 'citizen', ?)
                """,
                (clean_name, clean_email, phone.strip(), ward.strip(), password_hash, now),
            )
            conn.commit()
            user_id = cur.lastrowid

        return {
            "id": user_id,
            "name": clean_name,
            "email": clean_email,
            "phone": phone.strip(),
            "ward": ward.strip(),
            "role": "citizen",
            "created_at": now,
        }

    def get_user_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        """Fetches a citizen account (including password_hash) by email."""
        clean_email = email.strip().lower()
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM users WHERE LOWER(email) = ?",
                (clean_email,),
            ).fetchone()
            return dict(row) if row else None

    def list_user_complaints(self, user_id: Any, email: str = "", limit: int = 100) -> List[Dict[str, Any]]:
        """Returns complaints submitted by the authenticated citizen, newest first."""
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM complaints
                WHERE submitted_by_user_id = ? OR (submitted_by_email != '' AND LOWER(submitted_by_email) = LOWER(?))
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (str(user_id), email or "", limit),
            ).fetchall()
            return [self._row_to_dict(r) for r in rows]

    @staticmethod
    def _row_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
        d = dict(row)
        d["has_real_photo"] = bool(d.get("has_real_photo", 0))
        return d
