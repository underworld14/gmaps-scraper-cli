"""
Tests for scraper module.
"""
import pytest
from unittest.mock import MagicMock

from gmaps_scraper.scraper import GoogleMapsScraper, BulkScraper
from gmaps_scraper.models import SearchConfig, Business


class TestGoogleMapsScraper:
    """Tests for GoogleMapsScraper class."""
    
    @pytest.mark.unit
    def test_scraper_initialization(self, sample_search_config):
        """Test scraper initialization."""
        scraper = GoogleMapsScraper(sample_search_config)
        
        assert scraper.config == sample_search_config
        assert scraper.search_id is not None
        assert len(scraper.search_id) == 8
        assert scraper.businesses == []
    
    @pytest.mark.unit
    def test_clean_phone(self, sample_search_config):
        """Test phone number cleaning."""
        scraper = GoogleMapsScraper(sample_search_config)
        
        # Test various phone formats
        assert scraper._clean_phone("+62 812-3456-7890") == "+62 812-3456-7890"
        assert scraper._clean_phone("081234567890") == "081234567890"
        assert scraper._clean_phone("(021) 123-4567") == "021 123-4567"
    
    @pytest.mark.unit
    def test_passes_filters_no_filter(self, sample_search_config):
        """Test filter check with no min_rating set."""
        sample_search_config.min_rating = None
        scraper = GoogleMapsScraper(sample_search_config)
        
        business = Business(name="Test", rating=3.0)
        assert scraper._passes_filters(business) is True
    
    @pytest.mark.unit
    def test_passes_filters_with_rating(self, sample_search_config):
        """Test filter check with min_rating set."""
        sample_search_config.min_rating = 4.0
        scraper = GoogleMapsScraper(sample_search_config)
        
        # Business with rating above threshold
        business_high = Business(name="Test High", rating=4.5)
        assert scraper._passes_filters(business_high) is True
        
        # Business with rating below threshold
        business_low = Business(name="Test Low", rating=3.5)
        assert scraper._passes_filters(business_low) is False
    
    @pytest.mark.unit
    def test_passes_filters_no_business_rating(self, sample_search_config):
        """Test filter check when business has no rating."""
        sample_search_config.min_rating = 4.0
        scraper = GoogleMapsScraper(sample_search_config)
        
        business = Business(name="Test", rating=None)
        assert scraper._passes_filters(business) is True

    @pytest.mark.unit
    def test_extract_phone_candidate_from_data_item_id(self, sample_search_config):
        """Phone parser should extract tel values from data-item-id patterns."""
        scraper = GoogleMapsScraper(sample_search_config)

        phone = scraper._extract_phone_candidate("phone:tel:+62 812-3456-7890")

        assert phone == "+62 812-3456-7890"

    @pytest.mark.unit
    def test_extract_address_from_panel_prefers_address_fields(self, sample_search_config):
        """Address extraction should read concrete address content from panel selectors."""
        scraper = GoogleMapsScraper(sample_search_config)

        class FakeElement:
            def __init__(self, inner_text: str = "", attrs=None):
                self._inner_text = inner_text
                self._attrs = attrs or {}

            def inner_text(self):
                return self._inner_text

            def get_attribute(self, key: str):
                return self._attrs.get(key)

        class FakePanel:
            def __init__(self, mapping):
                self.mapping = mapping

            def query_selector_all(self, selector: str):
                return self.mapping.get(selector, [])

        panel = FakePanel(
            {
                "button[data-item-id='address']": [
                    FakeElement("Address: Jl. Kaliurang No. 10, Yogyakarta")
                ]
            }
        )

        address = scraper._extract_address_from_panel(panel)

        assert address == "Jl. Kaliurang No. 10, Yogyakarta"

    @pytest.mark.unit
    def test_extract_phone_from_panel_uses_aria_label_fallback(self, sample_search_config):
        """Phone extraction should support localized aria-label text."""
        scraper = GoogleMapsScraper(sample_search_config)

        class FakeElement:
            def __init__(self, attrs=None):
                self._attrs = attrs or {}

            def inner_text(self):
                return ""

            def get_attribute(self, key: str):
                return self._attrs.get(key)

        class FakePanel:
            def __init__(self, mapping):
                self.mapping = mapping

            def query_selector_all(self, selector: str):
                return self.mapping.get(selector, [])

        panel = FakePanel(
            {
                "[aria-label*='Telepon']": [
                    FakeElement({"aria-label": "Telepon: +62 812 2222 3333"})
                ]
            }
        )

        phone = scraper._extract_phone_from_panel(panel)

        assert phone == "+62 812 2222 3333"


class TestBulkScraper:
    """Tests for BulkScraper class."""
    
    @pytest.mark.unit
    def test_bulk_scraper_initialization(self, sample_search_config):
        """Test bulk scraper initialization."""
        configs = [sample_search_config, sample_search_config]
        bulk = BulkScraper(configs)
        
        assert bulk.configs == configs
        assert bulk.results == []
    
    @pytest.mark.unit
    def test_scrape_all(self, mocker, sample_search_config):
        """Test scraping multiple configs."""
        # Setup mock
        mock_result = MagicMock()
        mock_result.error = None
        mock_result.total_found = 5
        
        mock_scraper = MagicMock()
        mock_scraper.scrape.return_value = mock_result
        
        mocker.patch(
            'gmaps_scraper.scraper.GoogleMapsScraper',
            return_value=mock_scraper
        )
        
        # Run test
        configs = [sample_search_config, sample_search_config]
        bulk = BulkScraper(configs)
        results = bulk.scrape_all()
        
        assert len(results) == 2

    @pytest.mark.unit
    def test_scrape_all_empty_configs(self):
        """Test scrape_all with no configs returns an empty list."""
        bulk = BulkScraper([])
        assert bulk.scrape_all() == []

    @pytest.mark.unit
    def test_scrape_all_preserves_config_order_with_parallel_execution(self, mocker):
        """Results should remain in input order even when searches finish out of order."""
        from gmaps_scraper.models import SearchResult, SearchConfig

        config_slow = SearchConfig(query="q1", location="L", max_results=1)
        config_fast = SearchConfig(query="q2", location="L", max_results=1)

        class FakeScraper:
            def __init__(self, config):
                self.config = config

            def scrape(self):
                import time

                if self.config.query == "q1":
                    time.sleep(0.05)
                else:
                    time.sleep(0.01)

                return SearchResult(
                    search_id=f"id-{self.config.query}",
                    config=self.config,
                    businesses=[],
                    total_found=0,
                    search_duration_seconds=0.0,
                )

        mocker.patch("gmaps_scraper.scraper.GoogleMapsScraper", FakeScraper)

        bulk = BulkScraper([config_slow, config_fast], max_workers=2)
        results = bulk.scrape_all()

        assert [result.config.query for result in results] == ["q1", "q2"]


class TestScraperIntegration:
    """Integration tests for scraper (marked as slow)."""
    
    @pytest.mark.slow
    @pytest.mark.integration
    def test_scrape_real_search(self):
        """Test actual scraping (slow, requires internet)."""
        config = SearchConfig(
            query="restaurant",
            location="Yogyakarta",
            max_results=5,
            headless=True
        )
        
        scraper = GoogleMapsScraper(config)
        result = scraper.scrape()
        
        # Should complete without error
        assert result is not None
        assert result.search_id is not None
        assert isinstance(result.total_found, int)
        
        # If successful, should have businesses or an error
        assert result.businesses is not None or result.error is not None


class TestSearchConfigVariations:
    """Tests for different search configurations."""
    
    @pytest.mark.unit
    def test_config_with_all_options(self):
        """Test config with all options set."""
        config = SearchConfig(
            query="cafe",
            location="Jakarta",
            max_results=50,
            min_rating=4.5,
            headless=False,
            slow_mo=200,
            timeout=60000
        )
        
        scraper = GoogleMapsScraper(config)
        assert scraper.config.max_results == 50
        assert scraper.config.min_rating == 4.5
        assert scraper.config.headless is False
    
    @pytest.mark.unit
    def test_config_indonesian_cities(self):
        """Test config with various Indonesian cities."""
        cities = ["Yogyakarta", "Jakarta", "Bandung", "Surabaya", "Bali"]
        
        for city in cities:
            config = SearchConfig(query="restaurant", location=city)
            scraper = GoogleMapsScraper(config)
            assert scraper.config.location == city
    
    @pytest.mark.unit
    def test_config_various_queries(self):
        """Test config with various business queries."""
        queries = ["restaurant", "cafe", "toko", "hotel", "apotek"]
        
        for query in queries:
            config = SearchConfig(query=query, location="Yogyakarta")
            scraper = GoogleMapsScraper(config)
            assert scraper.config.query == query


class TestErrorHandling:
    """Tests for error handling in scraper."""
    
    @pytest.mark.unit
    def test_scrape_handles_exception(self, mocker, sample_search_config):
        """Test that scrape handles exceptions gracefully."""
        mocker.patch(
            'gmaps_scraper.scraper.sync_playwright',
            side_effect=Exception("Browser failed to start")
        )
        
        scraper = GoogleMapsScraper(sample_search_config)
        result = scraper.scrape()
        
        assert result.error is not None
        assert "Browser failed to start" in result.error
        assert result.total_found == 0
