"""
Tests for data models.
"""
import pytest
from datetime import datetime

from gmaps_scraper.models import Business, SearchConfig, SearchResult


class TestBusiness:
    """Tests for Business model."""
    
    @pytest.mark.unit
    def test_business_creation(self, sample_business):
        """Test creating a business instance."""
        assert sample_business.id == 1
        assert sample_business.name == "Test Warung"
        assert sample_business.rating == 4.5
        assert sample_business.contact_status == "not_contacted"
    
    @pytest.mark.unit
    def test_business_default_contact_status(self):
        """Test that default contact status is 'not_contacted'."""
        business = Business(name="Test")
        assert business.contact_status == "not_contacted"
    
    @pytest.mark.unit
    def test_business_optional_fields(self):
        """Test that optional fields can be None."""
        business = Business(name="Minimal Business")
        assert business.address is None
        assert business.phone is None
        assert business.rating is None
    
    @pytest.mark.unit
    def test_business_serialization(self, sample_business):
        """Test business model serialization."""
        data = sample_business.model_dump()
        assert data["name"] == "Test Warung"
        assert data["rating"] == 4.5
        assert "created_at" in data
    
    @pytest.mark.unit
    def test_business_deserialization(self):
        """Test business model deserialization."""
        data = {
            "name": "New Business",
            "rating": 4.0,
            "contact_status": "contacted"
        }
        business = Business(**data)
        assert business.name == "New Business"
        assert business.rating == 4.0


class TestSearchConfig:
    """Tests for SearchConfig model."""
    
    @pytest.mark.unit
    def test_search_config_creation(self, sample_search_config):
        """Test creating a search config instance."""
        assert sample_search_config.query == "restaurant"
        assert sample_search_config.location == "Yogyakarta"
        assert sample_search_config.max_results == 30
        assert sample_search_config.min_rating == 4.0
    
    @pytest.mark.unit
    def test_search_config_defaults(self):
        """Test default values for search config."""
        config = SearchConfig(query="cafe", location="Jakarta")
        assert config.max_results == 30
        assert config.headless is True
        assert config.slow_mo == 100
        assert config.timeout == 30000
        assert config.min_rating is None
    
    @pytest.mark.unit
    def test_search_config_serialization(self, sample_search_config):
        """Test search config serialization."""
        data = sample_search_config.model_dump()
        assert data["query"] == "restaurant"
        assert data["location"] == "Yogyakarta"
        assert data["headless"] is True


class TestSearchResult:
    """Tests for SearchResult model."""
    
    @pytest.mark.unit
    def test_search_result_creation(self, sample_search_result, sample_search_config, sample_businesses):
        """Test creating a search result instance."""
        assert sample_search_result.search_id == "abc123"
        assert sample_search_result.config == sample_search_config
        assert len(sample_search_result.businesses) == len(sample_businesses)
        assert sample_search_result.total_found == 3
        assert sample_search_result.search_duration_seconds == 45.5
    
    @pytest.mark.unit
    def test_search_result_empty_businesses(self, sample_search_config):
        """Test search result with empty businesses list."""
        result = SearchResult(
            search_id="empty123",
            config=sample_search_config,
            businesses=[],
            total_found=0,
            search_duration_seconds=0.0
        )
        assert result.total_found == 0
        assert len(result.businesses) == 0
    
    @pytest.mark.unit
    def test_search_result_with_error(self, sample_search_config):
        """Test search result with error."""
        result = SearchResult(
            search_id="error123",
            config=sample_search_config,
            businesses=[],
            total_found=0,
            search_duration_seconds=10.0,
            error="Connection timeout"
        )
        assert result.error == "Connection timeout"
