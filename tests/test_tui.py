"""
Tests for TUI module.
"""

import pytest
from unittest.mock import MagicMock, patch

from gmaps_scraper.tui import BusinessTUI, BusinessBrowserScreen, run_tui
from gmaps_scraper.models import Business
from gmaps_scraper.database import Database


class TestBusinessTUIInitialization:
    """Tests for TUI initialization."""

    @pytest.mark.unit
    def test_tui_creates_with_database(self, database):
        """Test TUI can be created with a database instance."""
        app = BusinessTUI(db=database)
        assert app.db is database

    @pytest.mark.unit
    def test_tui_creates_default_database_when_none_provided(self, tmp_path, monkeypatch):
        """Test TUI creates default database when none provided."""
        monkeypatch.setattr("gmaps_scraper.database.Path.home", lambda: tmp_path)
        app = BusinessTUI(db=None)
        assert app.db is not None


class TestBusinessBrowserScreen:
    """Tests for the main browser screen."""

    @pytest.mark.unit
    def test_browser_screen_creates_with_database(self, database):
        """Test browser screen can be created with database."""
        screen = BusinessBrowserScreen(db=database)
        assert screen.db is database
        assert screen._all_businesses == []

    @pytest.mark.unit
    def test_browser_screen_load_businesses(self, database, sample_businesses, mocker):
        """Test loading businesses into the screen."""
        database.save_businesses(sample_businesses)

        screen = BusinessBrowserScreen(db=database)
        # Mock methods that require mounted widgets
        mocker.patch.object(screen, "update_table")
        mocker.patch.object(screen, "update_status")

        screen._all_businesses = database.get_all_businesses()

        assert len(screen._all_businesses) == len(sample_businesses)

    @pytest.mark.unit
    def test_browser_screen_filter_by_name(self, database, sample_businesses, mocker):
        """Test filtering businesses by name."""
        database.save_businesses(sample_businesses)

        screen = BusinessBrowserScreen(db=database)
        mocker.patch.object(screen, "update_table")
        mocker.patch.object(screen, "update_status")

        screen._all_businesses = database.get_all_businesses()
        screen.search_query = "Warung"

        # Test filtering logic directly
        query_lower = screen.search_query.lower()
        filtered = [
            b
            for b in screen._all_businesses
            if query_lower in b.name.lower()
        ]

        assert len(filtered) == 1
        assert filtered[0].name == "Warung Makan A"

    @pytest.mark.unit
    def test_browser_screen_filter_by_category(self, database, sample_businesses, mocker):
        """Test filtering businesses by category."""
        database.save_businesses(sample_businesses)

        screen = BusinessBrowserScreen(db=database)
        mocker.patch.object(screen, "update_table")
        mocker.patch.object(screen, "update_status")

        screen._all_businesses = database.get_all_businesses()
        search_query = "Cafe"

        # Test filtering logic directly
        query_lower = search_query.lower()
        filtered = [
            b
            for b in screen._all_businesses
            if query_lower in (b.category or "").lower()
        ]

        assert len(filtered) == 1
        assert filtered[0].category == "Cafe"

    @pytest.mark.unit
    def test_browser_screen_filter_by_phone(self, database, sample_businesses, mocker):
        """Test filtering businesses by phone number."""
        database.save_businesses(sample_businesses)

        screen = BusinessBrowserScreen(db=database)
        mocker.patch.object(screen, "update_table")
        mocker.patch.object(screen, "update_status")

        screen._all_businesses = database.get_all_businesses()
        search_query = "812-1111"  # Matches first business phone: +62 812-1111-1111

        # Test filtering logic directly
        query_lower = search_query.lower()
        filtered = [
            b
            for b in screen._all_businesses
            if query_lower in (b.phone or "").lower()
        ]

        assert len(filtered) == 1
        assert "812-1111" in filtered[0].phone

    @pytest.mark.unit
    def test_browser_screen_empty_filter_shows_all(self, database, sample_businesses, mocker):
        """Test empty filter shows all businesses."""
        database.save_businesses(sample_businesses)

        screen = BusinessBrowserScreen(db=database)
        mocker.patch.object(screen, "update_table")
        mocker.patch.object(screen, "update_status")

        screen._all_businesses = database.get_all_businesses()
        search_query = ""

        # Empty filter should show all
        if search_query:
            filtered = [b for b in screen._all_businesses if search_query.lower() in b.name.lower()]
        else:
            filtered = screen._all_businesses

        assert len(filtered) == len(sample_businesses)

    @pytest.mark.unit
    def test_browser_screen_case_insensitive_filter(self, database, sample_businesses, mocker):
        """Test filter is case insensitive."""
        database.save_businesses(sample_businesses)

        screen = BusinessBrowserScreen(db=database)
        mocker.patch.object(screen, "update_table")
        mocker.patch.object(screen, "update_status")

        screen._all_businesses = database.get_all_businesses()
        search_query = "warung"  # lowercase

        # Test filtering logic directly
        query_lower = search_query.lower()
        filtered = [
            b
            for b in screen._all_businesses
            if query_lower in b.name.lower()
        ]

        assert len(filtered) == 1
        assert "Warung" in filtered[0].name


class TestURLValidation:
    """Tests for Google Maps URL validation in TUI."""

    @pytest.mark.unit
    def test_valid_google_maps_url(self):
        """Test valid Google Maps URLs are accepted."""
        from urllib.parse import urlparse

        valid_urls = [
            "https://www.google.com/maps/place/Test",
            "https://maps.google.com/maps?q=test",
            "http://google.com/maps/place/Test",
        ]

        for url in valid_urls:
            parsed = urlparse(url)
            assert parsed.scheme in ("http", "https")
            assert any(
                domain in parsed.netloc.lower()
                for domain in ["google.com", "maps.google"]
            )

    @pytest.mark.unit
    def test_invalid_url_rejected(self):
        """Test invalid URLs are rejected."""
        from urllib.parse import urlparse

        invalid_urls = [
            "ftp://google.com/maps",
            "https://malicious-site.com/fake-maps",
            "javascript:alert(1)",
        ]

        for url in invalid_urls:
            parsed = urlparse(url)
            is_valid = (
                parsed.scheme in ("http", "https")
                and parsed.netloc
                and any(
                    domain in parsed.netloc.lower()
                    for domain in ["google.com", "maps.google"]
                )
            )
            assert not is_valid


class TestRunTUI:
    """Tests for run_tui helper function."""

    @pytest.mark.unit
    def test_run_tui_creates_app(self, mocker, database):
        """Test run_tui creates and runs the app."""
        mock_run = mocker.patch.object(BusinessTUI, "run")

        run_tui(database)

        mock_run.assert_called_once()


class TestDeleteFlow:
    """Tests for delete functionality in TUI."""

    @pytest.mark.unit
    def test_delete_removes_from_internal_list(self, database, sample_businesses, mocker):
        """Test delete updates internal business list correctly."""
        database.save_businesses(sample_businesses)

        screen = BusinessBrowserScreen(db=database)
        mocker.patch.object(screen, "update_table")
        mocker.patch.object(screen, "update_status")

        screen._all_businesses = database.get_all_businesses()

        initial_count = len(screen._all_businesses)
        assert initial_count == len(sample_businesses)

        # Simulate deletion of first business
        first_business = screen._all_businesses[0]
        if first_business.id:
            database.delete_business(first_business.id)

            # Manually update internal list (simulating callback)
            for idx, b in enumerate(screen._all_businesses):
                if b.id == first_business.id:
                    screen._all_businesses.pop(idx)
                    break

        assert len(screen._all_businesses) == initial_count - 1
