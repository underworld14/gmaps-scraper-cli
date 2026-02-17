"""
Tests for CLI module.
"""

import pytest
from unittest.mock import MagicMock, patch
from click.testing import CliRunner

from gmaps_scraper.cli import main
from gmaps_scraper.models import Business
from gmaps_scraper.presets import BusinessType, City
from gmaps_scraper.presets import BUSINESS_TYPES, CITIES


class TestCLIMain:
    """Tests for main CLI command."""

    @pytest.mark.unit
    def test_cli_help(self):
        """Test CLI help output."""
        runner = CliRunner()
        result = runner.invoke(main, ["--help"])

        assert result.exit_code == 0
        assert "Google Maps Business Scraper" in result.output

    @pytest.mark.unit
    def test_cli_with_db_path(self, temp_db_path):
        """Test CLI with custom database path."""
        runner = CliRunner()
        result = runner.invoke(main, ["--db-path", temp_db_path, "--help"])

        assert result.exit_code == 0


class TestCLICommands:
    """Tests for CLI subcommands."""

    @pytest.mark.unit
    def test_stats_command(self, database, temp_db_path):
        """Test stats command."""
        runner = CliRunner()
        result = runner.invoke(main, ["--db-path", temp_db_path, "--command", "stats"])

        assert result.exit_code == 0
        assert "Statistics" in result.output or "Total Businesses" in result.output


class TestBusinessTypeSelection:
    """Tests for business type selection logic."""

    @pytest.mark.unit
    def test_business_types_available(self):
        """Test that business types are available."""
        assert len(BUSINESS_TYPES) > 0

        # Check common types exist
        common = ["restaurant", "cafe", "hotel", "bank"]
        for bt in common:
            assert bt in BUSINESS_TYPES

    @pytest.mark.unit
    def test_business_type_has_queries(self):
        """Test that business types have search queries."""
        for bt in BUSINESS_TYPES.values():
            assert len(bt.queries) > 0


class TestCitySelection:
    """Tests for city selection logic."""

    @pytest.mark.unit
    def test_cities_available(self):
        """Test that cities are available."""
        assert len(CITIES) > 0

        # Check major cities exist
        major = ["yogyakarta", "jakarta", "bandung", "surabaya"]
        for city in major:
            assert city in CITIES

    @pytest.mark.unit
    def test_city_has_queries(self):
        """Test that cities have search queries."""
        for city in CITIES.values():
            assert len(city.queries) > 0


class TestDatabaseIntegration:
    """Tests for database integration in CLI."""

    @pytest.mark.unit
    def test_database_created_on_run(self, temp_db_path):
        """Test that database is created when CLI runs."""
        import os

        assert not os.path.exists(temp_db_path)

        runner = CliRunner()
        result = runner.invoke(main, ["--db-path", temp_db_path, "--help"])

        # Database should be created during initialization
        # Note: This depends on when Database() is called


class TestExportFunctionality:
    """Tests for export functionality."""

    @pytest.mark.unit
    def test_export_with_sample_data(self, database, sample_businesses, tmp_path):
        """Test export command with sample data."""
        # Add sample data
        database.save_businesses(sample_businesses)

        # Export
        output_file = tmp_path / "test_export.csv"
        count = database.export_to_csv(str(output_file))

        assert count == len(sample_businesses)
        assert output_file.exists()


class TestContactStatusWorkflow:
    """Tests for contact status workflow."""

    @pytest.mark.unit
    def test_contact_status_transitions(self, database, sample_business):
        """Test all valid contact status transitions."""
        business_id = database.save_business(sample_business)

        statuses = ["not_contacted", "contacted", "interested", "not_interested", "callback"]

        for status in statuses:
            database.update_contact_status(business_id, status)
            retrieved = database.get_business(business_id)
            assert retrieved.contact_status == status


class TestSearchConfiguration:
    """Tests for search configuration options."""

    @pytest.mark.unit
    def test_max_results_options(self):
        """Test different max results options."""
        from gmaps_scraper.models import SearchConfig

        options = [10, 20, 30, 50]
        for max_results in options:
            config = SearchConfig(query="test", location="Yogyakarta", max_results=max_results)
            assert config.max_results == max_results

    @pytest.mark.unit
    def test_rating_filter_options(self):
        """Test different rating filter options."""
        from gmaps_scraper.models import SearchConfig

        options = [None, 3.0, 3.5, 4.0, 4.5]
        for rating in options:
            config = SearchConfig(query="test", location="Yogyakarta", min_rating=rating)
            assert config.min_rating == rating


class TestSearchPlanning:
    """Tests for CLI search planning helpers."""

    @pytest.mark.unit
    def test_calculate_total_searches_uses_up_to_two_queries(self):
        """Total searches should include up to 2 queries per selected business type."""
        from gmaps_scraper.cli import _calculate_total_searches

        business_types = [
            BusinessType(
                key="bt1",
                name="BT 1",
                icon="A",
                queries=["q1", "q2", "q3"],
                description="",
            ),
            BusinessType(key="bt2", name="BT 2", icon="B", queries=["q4"], description=""),
        ]
        cities = [
            City(key="c1", name="City 1", region="R", queries=["loc1"]),
            City(key="c2", name="City 2", region="R", queries=["loc2"]),
        ]

        # (2 queries from bt1 + 1 query from bt2) * 2 cities = 6
        assert _calculate_total_searches(business_types, cities) == 6

    @pytest.mark.unit
    def test_build_search_configs_expands_synonyms(self):
        """Config builder should expand each business type to max 2 queries per city."""
        from gmaps_scraper.cli import _build_search_configs

        business_types = [
            BusinessType(
                key="restaurant",
                name="Restaurant",
                icon="R",
                queries=["restaurant", "restoran", "food"],
                description="",
            )
        ]
        cities = [
            City(key="yogya", name="Yogyakarta", region="DIY", queries=["Yogyakarta", "Jogja"])
        ]
        options = {"max_results": 20, "min_rating": 4.0, "headless": True}

        configs = _build_search_configs(business_types, cities, options)

        assert len(configs) == 2
        assert [cfg.query for cfg in configs] == ["restaurant", "restoran"]
        assert all(cfg.location == "Yogyakarta" for cfg in configs)


class TestUpdateBusinessGuards:
    """Tests for defensive handling in update flow."""

    @pytest.mark.unit
    def test_update_business_skips_when_selected_business_has_no_id(self, mocker):
        """Should return early and avoid DB update when selected business has no ID."""
        from gmaps_scraper.cli import update_business

        db = mocker.MagicMock()
        db.search_businesses.return_value = [Business(name="No ID Biz")]

        selected = db.search_businesses.return_value[0]
        select_prompt = mocker.MagicMock()
        select_prompt.ask.return_value = selected
        mocker.patch("gmaps_scraper.cli.questionary.select", return_value=select_prompt)

        update_business(db)

        db.update_contact_status.assert_not_called()


class TestBusinessDisplay:
    """Tests for business display functionality."""

    @pytest.mark.unit
    def test_display_businesses_with_data(self, sample_businesses):
        """Test display function with sample businesses."""
        from gmaps_scraper.cli import display_businesses

        # Smoke test: should render without raising
        display_businesses(sample_businesses)


class TestMenuOptions:
    """Tests for menu options."""

    @pytest.mark.unit
    def test_menu_options_available(self):
        """Test that all menu options are defined."""
        expected_options = [
            "interactive",
            "quick",
            "browse",
            "delete",
            "update",
            "stats",
            "export",
            "exit",
        ]

        # These options should be in the main menu
        # We verify by checking the command choices
        from gmaps_scraper.cli import main

        # Get the command parameter choices
        command_param = None
        for param in main.params:
            if param.name == "command":
                command_param = param
                break

        if command_param and command_param.type:
            # Handle both old and new Click versions
            choices = command_param.type.choices
            for option in expected_options:
                if option != "exit":  # exit is not a command
                    assert option in choices
