"""
Tests for database module.
"""
import os
import csv
import json
import pytest
from datetime import datetime

from gmaps_scraper.models import Business, SearchConfig, SearchResult
from gmaps_scraper.database import Database


class TestDatabaseInitialization:
    """Tests for database initialization."""
    
    @pytest.mark.unit
    def test_database_creates_file(self, temp_db_path):
        """Test that database creates the file on initialization."""
        assert not os.path.exists(temp_db_path)
        db = Database(temp_db_path)
        assert os.path.exists(temp_db_path)
    
    @pytest.mark.unit
    def test_database_creates_tables(self, database):
        """Test that database creates required tables."""
        # Try to query the tables - should not raise error
        stats = database.get_statistics()
        assert "total_businesses" in stats
        assert "total_searches" in stats

    @pytest.mark.unit
    def test_default_database_path_uses_config_directory(self, monkeypatch, tmp_path):
        """Default DB path should resolve under ~/.gmaps-scrape-config."""
        monkeypatch.setattr("gmaps_scraper.database.Path.home", lambda: tmp_path)

        db = Database()

        expected_path = tmp_path / ".gmaps-scrape-config" / "gmaps_businesses.db"
        assert db.db_path == expected_path
        assert expected_path.exists()

    @pytest.mark.unit
    def test_database_creates_parent_directories_for_custom_path(self, tmp_path):
        """Database should create missing parent directories for explicit db_path."""
        db_path = tmp_path / "nested" / "db" / "custom.db"

        Database(str(db_path))

        assert db_path.exists()


class TestBusinessCRUD:
    """Tests for business CRUD operations."""
    
    @pytest.mark.unit
    def test_save_business(self, database, sample_business):
        """Test saving a business."""
        business_id = database.save_business(sample_business)
        assert business_id is not None
        assert business_id > 0
    
    @pytest.mark.unit
    def test_get_business(self, database, sample_business):
        """Test retrieving a business by ID."""
        business_id = database.save_business(sample_business)
        retrieved = database.get_business(business_id)
        
        assert retrieved is not None
        assert retrieved.name == sample_business.name
        assert retrieved.rating == sample_business.rating
    
    @pytest.mark.unit
    def test_get_nonexistent_business(self, database):
        """Test retrieving a non-existent business."""
        retrieved = database.get_business(99999)
        assert retrieved is None
    
    @pytest.mark.unit
    def test_save_multiple_businesses(self, database, sample_businesses):
        """Test saving multiple businesses."""
        count = database.save_businesses(sample_businesses)
        assert count == len(sample_businesses)
        
        stats = database.get_statistics()
        assert stats["total_businesses"] == len(sample_businesses)
    
    @pytest.mark.unit
    def test_update_existing_business(self, database, sample_business):
        """Test that saving an existing business updates it."""
        # Save first time
        id1 = database.save_business(sample_business)
        
        # Modify and save again
        sample_business.name = "Updated Name"
        id2 = database.save_business(sample_business)
        
        # Should get a new ID (INSERT OR REPLACE behavior)
        retrieved = database.get_business(id2)
        assert retrieved.name == "Updated Name"


class TestBusinessSearch:
    """Tests for business search functionality."""
    
    @pytest.mark.unit
    def test_search_all_businesses(self, database, sample_businesses):
        """Test searching without filters returns all businesses."""
        database.save_businesses(sample_businesses)
        results = database.search_businesses()
        
        assert len(results) == len(sample_businesses)
    
    @pytest.mark.unit
    def test_search_by_query(self, database, sample_businesses):
        """Test searching by name/address query."""
        database.save_businesses(sample_businesses)
        results = database.search_businesses(query="Warung")
        
        assert len(results) == 1
        assert results[0].name == "Warung Makan A"
    
    @pytest.mark.unit
    def test_search_by_category(self, database, sample_businesses):
        """Test searching by category."""
        database.save_businesses(sample_businesses)
        results = database.search_businesses(category="Cafe")
        
        assert len(results) == 1
        assert results[0].category == "Cafe"
    
    @pytest.mark.unit
    def test_search_by_location(self, database, sample_businesses):
        """Test searching by location."""
        database.save_businesses(sample_businesses)
        results = database.search_businesses(location="Yogyakarta")
        
        assert len(results) == len(sample_businesses)
    
    @pytest.mark.unit
    def test_search_by_min_rating(self, database, sample_businesses):
        """Test searching with minimum rating filter."""
        database.save_businesses(sample_businesses)
        results = database.search_businesses(min_rating=4.0)
        
        assert len(results) == 2  # Warung (4.5) and Cafe (4.0)
        for biz in results:
            assert biz.rating >= 4.0
    
    @pytest.mark.unit
    def test_search_by_max_rating(self, database, sample_businesses):
        """Test searching with maximum rating filter."""
        database.save_businesses(sample_businesses)
        results = database.search_businesses(max_rating=4.0)
        
        assert len(results) == 2  # Cafe (4.0) and Toko (3.5)
        for biz in results:
            assert biz.rating <= 4.0
    
    @pytest.mark.unit
    def test_search_by_contact_status(self, database, sample_businesses):
        """Test searching by contact status."""
        database.save_businesses(sample_businesses)
        results = database.search_businesses(contact_status="not_contacted")
        
        assert len(results) == 1
        assert results[0].contact_status == "not_contacted"
    
    @pytest.mark.unit
    def test_search_has_phone(self, database, sample_businesses):
        """Test searching for businesses with phone numbers."""
        database.save_businesses(sample_businesses)
        results = database.search_businesses(has_phone=True)
        
        assert len(results) == 2  # Warung and Cafe have phones
        for biz in results:
            assert biz.phone is not None and biz.phone != ""
    
    @pytest.mark.unit
    def test_search_no_phone(self, database, sample_businesses):
        """Test searching for businesses without phone numbers."""
        database.save_businesses(sample_businesses)
        results = database.search_businesses(has_phone=False)
        
        assert len(results) == 1  # Toko has no phone
    
    @pytest.mark.unit
    def test_search_with_limit(self, database, sample_businesses):
        """Test search with limit."""
        database.save_businesses(sample_businesses)
        results = database.search_businesses(limit=2)
        
        assert len(results) == 2


class TestContactStatus:
    """Tests for contact status updates."""
    
    @pytest.mark.unit
    def test_update_contact_status(self, database, sample_business):
        """Test updating contact status."""
        business_id = database.save_business(sample_business)
        
        success = database.update_contact_status(business_id, "contacted")
        assert success is True
        
        retrieved = database.get_business(business_id)
        assert retrieved.contact_status == "contacted"
    
    @pytest.mark.unit
    def test_update_contact_status_with_notes(self, database, sample_business):
        """Test updating contact status with notes."""
        business_id = database.save_business(sample_business)
        
        database.update_contact_status(business_id, "interested", "Wants demo")
        
        retrieved = database.get_business(business_id)
        assert retrieved.contact_status == "interested"
        assert retrieved.notes == "Wants demo"
    
    @pytest.mark.unit
    def test_update_contact_status_invalid_status(self, database, sample_business):
        """Test updating with invalid contact status."""
        business_id = database.save_business(sample_business)
        
        with pytest.raises(ValueError) as exc_info:
            database.update_contact_status(business_id, "invalid_status")
        
        assert "Invalid status" in str(exc_info.value)
    
    @pytest.mark.unit
    def test_update_nonexistent_business(self, database):
        """Test updating a non-existent business."""
        success = database.update_contact_status(99999, "contacted")
        assert success is False


class TestStatistics:
    """Tests for statistics functionality."""
    
    @pytest.mark.unit
    def test_empty_statistics(self, database):
        """Test statistics with empty database."""
        stats = database.get_statistics()
        
        assert stats["total_businesses"] == 0
        assert stats["total_searches"] == 0
        assert stats["average_rating"] == 0
        assert stats["by_contact_status"] == {}
    
    @pytest.mark.unit
    def test_statistics_with_data(self, database, sample_businesses):
        """Test statistics with data."""
        database.save_businesses(sample_businesses)
        
        stats = database.get_statistics()
        
        assert stats["total_businesses"] == 3
        assert stats["by_contact_status"]["not_contacted"] == 1
        assert stats["by_contact_status"]["contacted"] == 1
        assert stats["by_contact_status"]["interested"] == 1
        assert stats["average_rating"] == pytest.approx(4.0, 0.1)


class TestSearchHistory:
    """Tests for search history functionality."""
    
    @pytest.mark.unit
    def test_save_search_result(self, database, sample_search_result):
        """Test saving a search result."""
        database.save_search_result(sample_search_result)
        
        history = database.get_search_history()
        assert len(history) == 1
        assert history[0]["search_id"] == "abc123"
        assert history[0]["query"] == "restaurant"
    
    @pytest.mark.unit
    def test_search_result_with_error(self, database, sample_search_config):
        """Test saving a search result with error."""
        result = SearchResult(
            search_id="error123",
            config=sample_search_config,
            businesses=[],
            total_found=0,
            search_duration_seconds=0.0,
            error="Timeout"
        )
        database.save_search_result(result)
        
        history = database.get_search_history()
        assert history[0]["error"] == "Timeout"


class TestExportImport:
    """Tests for export/import functionality."""

    @pytest.mark.unit
    def test_export_to_csv(self, database, sample_businesses, tmp_path):
        """Test exporting to CSV with all Business fields."""
        database.save_businesses(sample_businesses)

        output_file = tmp_path / "export.csv"
        count = database.export_to_csv(str(output_file))

        assert count == len(sample_businesses)
        assert output_file.exists()

        # Verify CSV header includes all Business model fields
        with open(output_file, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        assert reader.fieldnames is not None
        assert set(reader.fieldnames) == set(Business.model_fields.keys())
        assert len(rows) == len(sample_businesses)

    @pytest.mark.unit
    def test_export_to_csv_with_filter(self, database, sample_businesses, tmp_path):
        """Test exporting to CSV with contact status filter."""
        database.save_businesses(sample_businesses)

        output_file = tmp_path / "filtered.csv"
        count = database.export_to_csv(str(output_file), {"contact_status": "not_contacted"})

        assert count == 1
    
    @pytest.mark.unit
    def test_import_from_json(self, database, sample_businesses, tmp_path):
        """Test importing from JSON."""
        # First export
        database.save_businesses(sample_businesses)
        output_file = tmp_path / "import_test.json"
        database.export_to_json(str(output_file))
        
        # Clear database by creating new instance
        new_db_path = str(tmp_path / "new.db")
        new_db = Database(new_db_path)
        
        # Import
        count = new_db.import_from_json(str(output_file))
        assert count == len(sample_businesses)
        
        # Verify
        stats = new_db.get_statistics()
        assert stats["total_businesses"] == len(sample_businesses)


class TestDelete:
    """Tests for delete functionality."""
    
    @pytest.mark.unit
    def test_delete_business(self, database, sample_business):
        """Test deleting a business."""
        business_id = database.save_business(sample_business)
        
        success = database.delete_business(business_id)
        assert success is True
        
        retrieved = database.get_business(business_id)
        assert retrieved is None
    
    @pytest.mark.unit
    def test_delete_nonexistent_business(self, database):
        """Test deleting a non-existent business."""
        success = database.delete_business(99999)
        assert success is False
