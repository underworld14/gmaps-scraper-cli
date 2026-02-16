"""
Data models for Google Maps scraper.
"""

from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field, field_validator


class Business(BaseModel):
    """Business model representing a scraped Google Maps business."""

    id: Optional[int] = None
    name: str = Field(..., description="Business name")
    address: Optional[str] = Field(None, description="Full address")
    phone: Optional[str] = Field(None, description="Phone number")
    website: Optional[str] = Field(None, description="Website URL")
    email: Optional[str] = Field(None, description="Email address")
    rating: Optional[float] = Field(None, description="Google rating (1-5)")
    review_count: Optional[int] = Field(None, description="Number of reviews")
    category: Optional[str] = Field(None, description="Business category")
    hours: Optional[str] = Field(None, description="Opening hours")
    latitude: Optional[float] = Field(None, description="Latitude coordinate")
    longitude: Optional[float] = Field(None, description="Longitude coordinate")
    google_maps_url: Optional[str] = Field(None, description="Google Maps URL")

    # Search metadata
    search_query: Optional[str] = Field(None, description="Search query used")
    location_searched: Optional[str] = Field(None, description="Location searched")

    # Contact tracking for door-to-door marketing
    contact_status: str = Field("not_contacted", description="Contact status")
    notes: Optional[str] = Field(None, description="Marketing notes")
    contacted_at: Optional[datetime] = Field(None, description="When contacted")

    # Timestamps
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)


class SearchConfig(BaseModel):
    """Configuration for a Google Maps search."""

    query: str = Field(..., description="Search query")
    location: str = Field(..., description="Location")
    max_results: int = Field(30, description="Maximum results to fetch")
    min_rating: Optional[float] = Field(None, description="Minimum rating filter")

    # Browser settings
    headless: bool = Field(True, description="Run browser in headless mode")
    slow_mo: int = Field(100, description="Slow down operations by milliseconds")
    timeout: int = Field(30000, description="Page load timeout in milliseconds")

    @field_validator("max_results")
    def validate_max_results(cls, v: int) -> int:
        if v < 1:
            raise ValueError("max_results must be at least 1")
        if v > 1000:
            raise ValueError("max_results must be at most 1000")
        return v


class SearchResult(BaseModel):
    """Result of a search operation."""

    search_id: str = Field(..., description="Unique search ID")
    config: SearchConfig
    businesses: List[Business] = Field(default_factory=list)
    total_found: int = 0
    search_duration_seconds: float = 0.0
    created_at: datetime = Field(default_factory=datetime.now)
    error: Optional[str] = None
