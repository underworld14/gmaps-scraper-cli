"""
Database module for storing and querying business data.
"""

import sqlite3
import csv
import json
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Dict, Any
from contextlib import contextmanager

from .models import Business, SearchConfig, SearchResult


class Database:
    """SQLite database handler for business data."""

    @staticmethod
    def default_config_dir() -> Path:
        """Return default app config directory path."""
        return Path.home() / ".gmaps-scrape-config"

    @classmethod
    def default_db_path(cls) -> Path:
        """Return default SQLite database path."""
        return cls.default_config_dir() / "gmaps_businesses.db"

    def __init__(self, db_path: Optional[str] = None):
        resolved_db_path = Path(db_path).expanduser() if db_path else self.default_db_path()
        self.db_path = resolved_db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    @contextmanager
    def _get_connection(self):
        """Get a database connection with row factory."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()

    def _init_db(self):
        """Initialize database tables."""
        with self._get_connection() as conn:
            cursor = conn.cursor()

            # Businesses table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS businesses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    address TEXT,
                    phone TEXT,
                    website TEXT,
                    email TEXT,
                    rating REAL,
                    review_count INTEGER,
                    category TEXT,
                    hours TEXT,
                    latitude REAL,
                    longitude REAL,
                    google_maps_url TEXT,
                    search_query TEXT,
                    location_searched TEXT,
                    contact_status TEXT DEFAULT 'not_contacted',
                    notes TEXT,
                    contacted_at TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Search history table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS search_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    search_id TEXT UNIQUE NOT NULL,
                    query TEXT NOT NULL,
                    location TEXT NOT NULL,
                    config_json TEXT NOT NULL,
                    total_found INTEGER DEFAULT 0,
                    search_duration_seconds REAL,
                    error TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Create indexes
            cursor.execute(
                "CREATE INDEX IF NOT EXISTS idx_businesses_category ON businesses(category)"
            )
            cursor.execute(
                "CREATE INDEX IF NOT EXISTS idx_businesses_location ON businesses(location_searched)"
            )
            cursor.execute(
                "CREATE INDEX IF NOT EXISTS idx_businesses_contact_status ON businesses(contact_status)"
            )
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_businesses_rating ON businesses(rating)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_businesses_name ON businesses(name)")

            conn.commit()

    def save_business(self, business: Business) -> int:
        """Save a business to database. Returns the business ID."""
        with self._get_connection() as conn:
            cursor = conn.cursor()

            # Check if business already exists (has an ID and exists in DB)
            if business.id:
                cursor.execute("SELECT id FROM businesses WHERE id = ?", (business.id,))
                existing = cursor.fetchone()
                if existing:
                    # Update existing business
                    cursor.execute(
                        """
                        UPDATE businesses SET
                            name = ?, address = ?, phone = ?, website = ?, email = ?,
                            rating = ?, review_count = ?, category = ?, hours = ?,
                            latitude = ?, longitude = ?, google_maps_url = ?,
                            search_query = ?, location_searched = ?, contact_status = ?,
                            notes = ?, contacted_at = ?, updated_at = ?
                        WHERE id = ?
                    """,
                        (
                            business.name,
                            business.address,
                            business.phone,
                            business.website,
                            business.email,
                            business.rating,
                            business.review_count,
                            business.category,
                            business.hours,
                            business.latitude,
                            business.longitude,
                            business.google_maps_url,
                            business.search_query,
                            business.location_searched,
                            business.contact_status,
                            business.notes,
                            business.contacted_at.isoformat() if business.contacted_at else None,
                            datetime.now().isoformat(),
                            business.id,
                        ),
                    )
                    conn.commit()
                    return business.id

            # Insert new business
            cursor.execute(
                """
                INSERT INTO businesses (
                    name, address, phone, website, email, rating, review_count,
                    category, hours, latitude, longitude, google_maps_url,
                    search_query, location_searched, contact_status, notes,
                    contacted_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
                (
                    business.name,
                    business.address,
                    business.phone,
                    business.website,
                    business.email,
                    business.rating,
                    business.review_count,
                    business.category,
                    business.hours,
                    business.latitude,
                    business.longitude,
                    business.google_maps_url,
                    business.search_query,
                    business.location_searched,
                    business.contact_status,
                    business.notes,
                    business.contacted_at.isoformat() if business.contacted_at else None,
                    datetime.now().isoformat(),
                ),
            )

            conn.commit()
            return cursor.lastrowid

    def save_businesses(self, businesses: List[Business]) -> int:
        """Save multiple businesses. Returns count saved."""
        count = 0
        for business in businesses:
            self.save_business(business)
            count += 1
        return count

    def save_search_result(self, result: SearchResult):
        """Save search result to history."""
        with self._get_connection() as conn:
            cursor = conn.cursor()

            cursor.execute(
                """
                INSERT OR REPLACE INTO search_history (
                    search_id, query, location, config_json, total_found,
                    search_duration_seconds, error, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
                (
                    result.search_id,
                    result.config.query,
                    result.config.location,
                    json.dumps(result.config.model_dump()),
                    result.total_found,
                    result.search_duration_seconds,
                    result.error,
                    result.created_at.isoformat(),
                ),
            )

            conn.commit()

    def get_business(self, business_id: int) -> Optional[Business]:
        """Get a single business by ID."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM businesses WHERE id = ?", (business_id,))
            row = cursor.fetchone()

            if row:
                return self._row_to_business(row)
            return None

    def search_businesses(
        self,
        query: Optional[str] = None,
        category: Optional[str] = None,
        location: Optional[str] = None,
        min_rating: Optional[float] = None,
        max_rating: Optional[float] = None,
        contact_status: Optional[str] = None,
        has_phone: Optional[bool] = None,
        has_website: Optional[bool] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[Business]:
        """Search businesses with filters."""
        with self._get_connection() as conn:
            cursor = conn.cursor()

            conditions = []
            params = []

            if query:
                conditions.append("(name LIKE ? OR address LIKE ?)")
                params.extend([f"%{query}%", f"%{query}%"])

            if category:
                conditions.append("category LIKE ?")
                params.append(f"%{category}%")

            if location:
                conditions.append("location_searched LIKE ?")
                params.append(f"%{location}%")

            if min_rating is not None:
                conditions.append("rating >= ?")
                params.append(min_rating)

            if max_rating is not None:
                conditions.append("rating <= ?")
                params.append(max_rating)

            if contact_status:
                conditions.append("contact_status = ?")
                params.append(contact_status)

            if has_phone is not None:
                if has_phone:
                    conditions.append("phone IS NOT NULL AND phone != ''")
                else:
                    conditions.append("(phone IS NULL OR phone = '')")

            if has_website is not None:
                if has_website:
                    conditions.append("website IS NOT NULL AND website != ''")
                else:
                    conditions.append("(website IS NULL OR website = '')")

            where_clause = " AND ".join(conditions) if conditions else "1=1"

            cursor.execute(
                f"""
                SELECT * FROM businesses
                WHERE {where_clause}
                ORDER BY rating DESC, review_count DESC
                LIMIT ? OFFSET ?
            """,
                (*params, limit, offset),
            )

            rows = cursor.fetchall()
            return [self._row_to_business(row) for row in rows]

    def get_all_businesses(self) -> List[Business]:
        """Get all businesses from database without limit."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT * FROM businesses
                ORDER BY rating DESC, review_count DESC
            """
            )
            rows = cursor.fetchall()
            return [self._row_to_business(row) for row in rows]

    def update_contact_status(
        self, business_id: int, status: str, notes: Optional[str] = None
    ) -> bool:
        """Update contact status for a business."""
        valid_statuses = ["not_contacted", "contacted", "interested", "not_interested", "callback"]
        if status not in valid_statuses:
            raise ValueError(f"Invalid status. Must be one of: {valid_statuses}")

        with self._get_connection() as conn:
            cursor = conn.cursor()

            update_fields = ["contact_status = ?", "updated_at = ?"]
            params = [status, datetime.now().isoformat()]

            if status in ["contacted", "interested", "not_interested", "callback"]:
                update_fields.append("contacted_at = ?")
                params.append(datetime.now().isoformat())

            if notes is not None:
                update_fields.append("notes = ?")
                params.append(notes)

            params.append(business_id)

            cursor.execute(
                f"""
                UPDATE businesses
                SET {", ".join(update_fields)}
                WHERE id = ?
            """,
                params,
            )

            conn.commit()
            return cursor.rowcount > 0

    def get_statistics(self) -> Dict[str, Any]:
        """Get database statistics."""
        with self._get_connection() as conn:
            cursor = conn.cursor()

            stats = {}

            cursor.execute("SELECT COUNT(*) FROM businesses")
            stats["total_businesses"] = cursor.fetchone()[0]

            cursor.execute("""
                SELECT contact_status, COUNT(*) as count
                FROM businesses
                GROUP BY contact_status
            """)
            stats["by_contact_status"] = {row[0]: row[1] for row in cursor.fetchall()}

            cursor.execute("""
                SELECT category, COUNT(*) as count
                FROM businesses
                WHERE category IS NOT NULL
                GROUP BY category
                ORDER BY count DESC
                LIMIT 10
            """)
            stats["top_categories"] = {row[0]: row[1] for row in cursor.fetchall()}

            cursor.execute("""
                SELECT location_searched, COUNT(*) as count
                FROM businesses
                WHERE location_searched IS NOT NULL
                GROUP BY location_searched
                ORDER BY count DESC
            """)
            stats["by_location"] = {row[0]: row[1] for row in cursor.fetchall()}

            cursor.execute("SELECT COUNT(*) FROM search_history")
            stats["total_searches"] = cursor.fetchone()[0]

            cursor.execute("SELECT AVG(rating) FROM businesses WHERE rating IS NOT NULL")
            stats["average_rating"] = cursor.fetchone()[0] or 0

            return stats

    def export_to_json(self, output_path: str, filters: Optional[Dict] = None):
        """Export businesses to JSON file."""
        if filters:
            businesses = self.search_businesses(**filters)
        else:
            businesses = self.search_businesses(limit=10000)

        data = {
            "exported_at": datetime.now().isoformat(),
            "total": len(businesses),
            "businesses": [b.model_dump() for b in businesses],
        }

        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False, default=str)

        return len(businesses)

    def export_to_csv(self, output_path: str, filters: Optional[Dict[str, Any]] = None) -> int:
        """Export businesses to CSV file with all Business fields."""
        search_filters = filters or {}
        businesses = self.search_businesses(**search_filters, limit=1000000)

        field_names = list(Business.model_fields.keys())

        with open(output_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=field_names)
            writer.writeheader()

            for business in businesses:
                row = {}
                for field_name in field_names:
                    value = getattr(business, field_name)
                    if isinstance(value, datetime):
                        row[field_name] = value.isoformat()
                    else:
                        row[field_name] = value
                writer.writerow(row)

        return len(businesses)

    def import_from_json(self, input_path: str) -> int:
        """Import businesses from JSON file."""
        with open(input_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        businesses = data.get("businesses", [])
        count = 0
        errors = 0

        for biz_data in businesses:
            # Validate required fields
            if "name" not in biz_data or not biz_data["name"]:
                errors += 1
                continue  # Skip invalid entries

            biz_data.pop("id", None)
            try:
                business = Business(**biz_data)
                self.save_business(business)
                count += 1
            except Exception as e:
                errors += 1
                continue  # Skip entries that fail validation

        if errors > 0:
            print(f"Warning: Skipped {errors} invalid entries during import")

        return count

    def get_search_history(self, limit: int = 20) -> List[Dict]:
        """Get search history."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT * FROM search_history
                ORDER BY created_at DESC
                LIMIT ?
            """,
                (limit,),
            )

            rows = cursor.fetchall()
            return [dict(row) for row in rows]

    def delete_business(self, business_id: int) -> bool:
        """Delete a business by ID."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM businesses WHERE id = ?", (business_id,))
            conn.commit()
            return cursor.rowcount > 0

    def delete_all_businesses(self) -> int:
        """Delete all businesses. Returns count deleted."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM businesses")
            conn.commit()
            return cursor.rowcount

    def _row_to_business(self, row: sqlite3.Row) -> Business:
        """Convert database row to Business model."""
        data = dict(row)

        for field in ["created_at", "updated_at", "contacted_at"]:
            if data.get(field):
                try:
                    data[field] = datetime.fromisoformat(data[field])
                except (ValueError, TypeError):
                    data[field] = None  # Set to None on parse failure

        return Business(**data)
