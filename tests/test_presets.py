"""
Tests for presets module.
"""
import pytest

from gmaps_scraper.presets import (
    BUSINESS_TYPES, CITIES,
    get_business_type, get_city,
    get_business_types_by_category, get_cities_by_region,
    BusinessType, City
)


class TestBusinessTypes:
    """Tests for business type presets."""
    
    @pytest.mark.unit
    def test_business_types_not_empty(self):
        """Test that business types dictionary is not empty."""
        assert len(BUSINESS_TYPES) > 0
    
    @pytest.mark.unit
    def test_business_type_structure(self):
        """Test that each business type has required fields."""
        for key, bt in BUSINESS_TYPES.items():
            assert isinstance(bt, BusinessType)
            assert bt.key == key
            assert bt.name
            assert bt.icon
            assert bt.queries
            assert len(bt.queries) > 0
            assert bt.description is not None
    
    @pytest.mark.unit
    def test_get_business_type_exists(self):
        """Test getting an existing business type."""
        bt = get_business_type("restaurant")
        assert bt is not None
        assert bt.key == "restaurant"
        assert bt.name == "Restaurant / Restoran"
    
    @pytest.mark.unit
    def test_get_business_type_not_exists(self):
        """Test getting a non-existent business type."""
        bt = get_business_type("nonexistent")
        assert bt is None
    
    @pytest.mark.unit
    def test_common_business_types_exist(self):
        """Test that common business types exist."""
        common_types = [
            "restaurant", "cafe", "warung", "bakery",
            "retail_store", "minimarket", "electronics",
            "laundry", "salon", "repair",
            "hotel", "pharmacy", "bank"
        ]
        for bt_key in common_types:
            assert bt_key in BUSINESS_TYPES, f"Missing business type: {bt_key}"
    
    @pytest.mark.unit
    def test_business_type_queries_not_empty(self):
        """Test that each business type has non-empty queries."""
        for bt in BUSINESS_TYPES.values():
            assert len(bt.queries) > 0
            for query in bt.queries:
                assert query.strip() != ""


class TestCities:
    """Tests for city presets."""
    
    @pytest.mark.unit
    def test_cities_not_empty(self):
        """Test that cities dictionary is not empty."""
        assert len(CITIES) > 0
    
    @pytest.mark.unit
    def test_city_structure(self):
        """Test that each city has required fields."""
        for key, city in CITIES.items():
            assert isinstance(city, City)
            assert city.key == key
            assert city.name
            assert city.region
            assert city.queries
            assert len(city.queries) > 0
    
    @pytest.mark.unit
    def test_get_city_exists(self):
        """Test getting an existing city."""
        city = get_city("yogyakarta")
        assert city is not None
        assert city.key == "yogyakarta"
        assert city.name == "Yogyakarta"
    
    @pytest.mark.unit
    def test_get_city_not_exists(self):
        """Test getting a non-existent city."""
        city = get_city("nonexistent")
        assert city is None
    
    @pytest.mark.unit
    def test_major_cities_exist(self):
        """Test that major Indonesian cities exist."""
        major_cities = [
            "yogyakarta", "jakarta", "bandung", "surabaya",
            "semarang", "solo", "malang", "bali",
            "medan", "makassar"
        ]
        for city_key in major_cities:
            assert city_key in CITIES, f"Missing city: {city_key}"
    
    @pytest.mark.unit
    def test_city_regions(self):
        """Test that cities have valid regions."""
        valid_regions = {
            "DI Yogyakarta", "Central Java", "DKI Jakarta",
            "West Java", "East Java", "Bali",
            "North Sumatra", "South Sumatra", "West Sumatra",
            "Riau", "Riau Islands", "Lampung",
            "South Sulawesi", "North Sulawesi",
            "West Kalimantan", "South Kalimantan", "East Kalimantan",
            "Banten"
        }
        for city in CITIES.values():
            assert city.region in valid_regions or "Java" in city.region or "Sumatra" in city.region or "Sulawesi" in city.region or "Kalimantan" in city.region


class TestBusinessTypesByCategory:
    """Tests for business types grouping by category."""
    
    @pytest.mark.unit
    def test_get_business_types_by_category(self):
        """Test getting business types grouped by category."""
        categories = get_business_types_by_category()
        
        assert isinstance(categories, dict)
        assert len(categories) > 0
        
        # Check common categories exist
        expected_categories = [
            "Food & Beverage", "Retail", "Services",
            "Hospitality", "Health", "Automotive",
            "Education", "Financial", "Other"
        ]
        for cat in expected_categories:
            assert cat in categories, f"Missing category: {cat}"
    
    @pytest.mark.unit
    def test_category_contains_valid_business_types(self):
        """Test that each category contains valid business types."""
        categories = get_business_types_by_category()
        
        for category, business_types in categories.items():
            assert len(business_types) > 0, f"Category {category} is empty"
            for bt in business_types:
                assert isinstance(bt, BusinessType)
                assert bt.key in BUSINESS_TYPES


class TestCitiesByRegion:
    """Tests for cities grouping by region."""
    
    @pytest.mark.unit
    def test_get_cities_by_region(self):
        """Test getting cities grouped by region."""
        regions = get_cities_by_region()
        
        assert isinstance(regions, dict)
        assert len(regions) > 0
    
    @pytest.mark.unit
    def test_region_contains_valid_cities(self):
        """Test that each region contains valid cities."""
        regions = get_cities_by_region()
        
        for region, cities in regions.items():
            assert len(cities) > 0, f"Region {region} is empty"
            for city in cities:
                assert isinstance(city, City)
                assert city.key in CITIES
                assert city.region == region
    
    @pytest.mark.unit
    def test_yogyakarta_region(self):
        """Test Yogyakarta region specifically."""
        regions = get_cities_by_region()
        
        assert "DI Yogyakarta" in regions
        yogyakarta_cities = regions["DI Yogyakarta"]
        city_names = [c.name for c in yogyakarta_cities]
        
        assert "Yogyakarta" in city_names
        assert "Sleman" in city_names
        assert "Bantul" in city_names


class TestBusinessTypeIcons:
    """Tests for business type icons."""
    
    @pytest.mark.unit
    def test_all_business_types_have_icons(self):
        """Test that all business types have icons."""
        for bt in BUSINESS_TYPES.values():
            assert bt.icon, f"Business type {bt.key} has no icon"
            assert len(bt.icon) > 0


class TestCityQueries:
    """Tests for city queries."""
    
    @pytest.mark.unit
    def test_yogyakarta_queries(self):
        """Test Yogyakarta has multiple queries."""
        city = get_city("yogyakarta")
        assert "Yogyakarta" in city.queries
        assert "Jogja" in city.queries
    
    @pytest.mark.unit
    def test_jakarta_queries(self):
        """Test Jakarta has area-specific queries."""
        city = get_city("jakarta")
        assert len(city.queries) > 1
        # Should include different areas of Jakarta
        assert any("Jakarta" in q for q in city.queries)


class TestBusinessTypeQueries:
    """Tests for business type queries."""
    
    @pytest.mark.unit
    def test_restaurant_queries(self):
        """Test restaurant has multiple queries."""
        bt = get_business_type("restaurant")
        assert "restaurant" in bt.queries
        assert "restoran" in bt.queries
    
    @pytest.mark.unit
    def test_cafe_queries(self):
        """Test cafe has multiple queries."""
        bt = get_business_type("cafe")
        assert "cafe" in bt.queries
        assert "coffee shop" in bt.queries or "kopi" in bt.queries
