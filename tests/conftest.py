"""
Pytest configuration and fixtures.
"""
import os
import tempfile
import pytest
from datetime import datetime
from pathlib import Path

# Add src to path for imports
import sys
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from gmaps_scraper.models import Business, SearchConfig, SearchResult
from gmaps_scraper.database import Database
from gmaps_scraper.presets import BusinessType, City


@pytest.fixture
def temp_db_path(tmp_path):
    """Create a temporary database file."""
    db_path = tmp_path / "test.db"
    yield str(db_path)
    # Cleanup handled by tmp_path


@pytest.fixture
def database(temp_db_path):
    """Create a fresh database instance."""
    return Database(temp_db_path)


@pytest.fixture
def sample_business():
    """Create a sample business for testing."""
    return Business(
        id=1,
        name="Test Warung",
        address="Jl. Test No. 123, Yogyakarta",
        phone="+62 812-3456-7890",
        website="https://testwarung.com",
        email="test@testwarung.com",
        rating=4.5,
        review_count=128,
        category="Restaurant",
        hours="Mon-Sun: 8AM-10PM",
        latitude=-7.7956,
        longitude=110.3695,
        google_maps_url="https://maps.google.com/?q=test",
        search_query="restaurant",
        location_searched="Yogyakarta",
        contact_status="not_contacted",
        notes=None,
        contacted_at=None,
        created_at=datetime.now(),
        updated_at=datetime.now()
    )


@pytest.fixture
def sample_businesses():
    """Create multiple sample businesses for testing."""
    return [
        Business(
            id=1,
            name="Warung Makan A",
            address="Jl. Malioboro No. 1",
            phone="+62 812-1111-1111",
            rating=4.5,
            review_count=100,
            category="Restaurant",
            search_query="restaurant",
            location_searched="Yogyakarta",
            contact_status="not_contacted",
            created_at=datetime.now(),
            updated_at=datetime.now()
        ),
        Business(
            id=2,
            name="Cafe B",
            address="Jl. Solo No. 2",
            phone="+62 812-2222-2222",
            rating=4.0,
            review_count=50,
            category="Cafe",
            search_query="cafe",
            location_searched="Yogyakarta",
            contact_status="contacted",
            notes="Spoke with owner",
            created_at=datetime.now(),
            updated_at=datetime.now()
        ),
        Business(
            id=3,
            name="Toko C",
            address="Jl. Magelang No. 3",
            phone=None,
            rating=3.5,
            review_count=25,
            category="Retail",
            search_query="toko",
            location_searched="Yogyakarta",
            contact_status="interested",
            created_at=datetime.now(),
            updated_at=datetime.now()
        ),
    ]


@pytest.fixture
def sample_search_config():
    """Create a sample search configuration."""
    return SearchConfig(
        query="restaurant",
        location="Yogyakarta",
        max_results=30,
        min_rating=4.0,
        headless=True,
        slow_mo=100,
        timeout=30000
    )


@pytest.fixture
def sample_search_result(sample_search_config, sample_businesses):
    """Create a sample search result."""
    return SearchResult(
        search_id="abc123",
        config=sample_search_config,
        businesses=sample_businesses,
        total_found=len(sample_businesses),
        search_duration_seconds=45.5,
        created_at=datetime.now()
    )


@pytest.fixture
def sample_business_type():
    """Create a sample business type preset."""
    return BusinessType(
        key="restaurant",
        name="Restaurant / Restoran",
        icon="🍽️",
        queries=["restaurant", "restoran"],
        description="Restaurants and dining establishments"
    )


@pytest.fixture
def sample_city():
    """Create a sample city preset."""
    return City(
        key="yogyakarta",
        name="Yogyakarta",
        region="DI Yogyakarta",
        queries=["Yogyakarta", "Jogja", "Yogya"]
    )


@pytest.fixture
def mock_page(mocker):
    """Create a mock Playwright page."""
    page = mocker.MagicMock()
    page.url = "https://www.google.com/maps/place/Test"
    return page


@pytest.fixture
def mock_browser(mocker):
    """Create a mock Playwright browser."""
    browser = mocker.MagicMock()
    return browser


@pytest.fixture
def mock_playwright(mocker, mock_browser, mock_page):
    """Create a mock Playwright instance."""
    pw = mocker.MagicMock()
    pw.chromium.launch.return_value = mock_browser
    mock_browser.new_context.return_value.new_page.return_value = mock_page
    return pw


# pytest-mock fixture
try:
    import pytest_mock
    pytestmark = pytest.mark.usefixtures("mocker")
except ImportError:
    pass
