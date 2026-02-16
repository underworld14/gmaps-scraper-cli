"""
Business type presets and location presets for the scraper.
"""
from dataclasses import dataclass
from typing import List, Optional


@dataclass
class BusinessType:
    """A business type preset."""
    key: str
    name: str
    icon: str
    queries: List[str]
    description: str


@dataclass
class City:
    """A city/location preset."""
    key: str
    name: str
    region: str
    queries: List[str]  # Different ways to search for this city


# Business type presets - organized by category
BUSINESS_TYPES = {
    # Food & Beverage
    "restaurant": BusinessType(
        key="restaurant",
        name="Restaurant / Restoran",
        icon="🍽️",
        queries=["restaurant", "restoran"],
        description="Restaurants and dining establishments"
    ),
    "cafe": BusinessType(
        key="cafe",
        name="Cafe / Coffee Shop",
        icon="☕",
        queries=["cafe", "coffee shop", "kopi"],
        description="Cafes and coffee shops"
    ),
    "warung": BusinessType(
        key="warung",
        name="Warung / Street Food",
        icon="🍜",
        queries=["warung", "warteg", "nasi", "street food"],
        description="Local eateries and street food vendors"
    ),
    "bakery": BusinessType(
        key="bakery",
        name="Bakery / Cake Shop",
        icon="🥐",
        queries=["bakery", "cake shop", "roti", "kue"],
        description="Bakeries and cake shops"
    ),
    "fast_food": BusinessType(
        key="fast_food",
        name="Fast Food",
        icon="🍔",
        queries=["fast food", "fried chicken", "burger"],
        description="Fast food restaurants"
    ),
    
    # Retail
    "retail_store": BusinessType(
        key="retail_store",
        name="Retail Store / Toko",
        icon="🛍️",
        queries=["toko", "retail store", "shop"],
        description="General retail stores"
    ),
    "minimarket": BusinessType(
        key="minimarket",
        name="Minimarket / Convenience Store",
        icon="🏪",
        queries=["minimarket", "convenience store", "alfamart", "indomaret"],
        description="Small convenience stores"
    ),
    "supermarket": BusinessType(
        key="supermarket",
        name="Supermarket / Grocery",
        icon="🛒",
        queries=["supermarket", "grocery store", "superindo"],
        description="Large grocery stores and supermarkets"
    ),
    "clothing": BusinessType(
        key="clothing",
        name="Clothing / Fashion",
        icon="👕",
        queries=["clothing store", "butik", "fashion", "pakaian"],
        description="Clothing and fashion stores"
    ),
    "electronics": BusinessType(
        key="electronics",
        name="Electronics / Gadget",
        icon="📱",
        queries=["electronics", "gadget store", "computer shop", "hp"],
        description="Electronics and gadget stores"
    ),
    "bookstore": BusinessType(
        key="bookstore",
        name="Bookstore / Stationery",
        icon="📚",
        queries=["bookstore", "stationery", "buku", "gramedia"],
        description="Bookstores and stationery shops"
    ),
    
    # Services
    "laundry": BusinessType(
        key="laundry",
        name="Laundry / Dry Clean",
        icon="🧺",
        queries=["laundry", "dry clean", "cuci"],
        description="Laundry and dry cleaning services"
    ),
    "salon": BusinessType(
        key="salon",
        name="Salon / Barbershop",
        icon="💇",
        queries=["salon", "barbershop", "pangkas rambut"],
        description="Hair and beauty salons"
    ),
    "repair": BusinessType(
        key="repair",
        name="Repair Service / Bengkel",
        icon="🔧",
        queries=["repair service", "bengkel", "service elektronik"],
        description="Repair services for electronics, vehicles, etc"
    ),
    "printing": BusinessType(
        key="printing",
        name="Printing / Fotocopy",
        icon="🖨️",
        queries=["printing", "fotocopy", "digital printing"],
        description="Printing and photocopy services"
    ),
    "tailor": BusinessType(
        key="tailor",
        name="Tailor / Jahit",
        icon="🪡",
        queries=["tailor", "penjahit", "konveksi"],
        description="Tailoring and sewing services"
    ),
    
    # Hospitality
    "hotel": BusinessType(
        key="hotel",
        name="Hotel / Penginapan",
        icon="🏨",
        queries=["hotel", "penginapan"],
        description="Hotels and accommodations"
    ),
    "homestay": BusinessType(
        key="homestay",
        name="Homestay / Guest House",
        icon="🏠",
        queries=["homestay", "guest house", "kos"],
        description="Homestays and guest houses"
    ),
    
    # Health
    "pharmacy": BusinessType(
        key="pharmacy",
        name="Pharmacy / Apotek",
        icon="💊",
        queries=["pharmacy", "apotek", "kimia farma"],
        description="Pharmacies and drug stores"
    ),
    "clinic": BusinessType(
        key="clinic",
        name="Clinic / Klinik",
        icon="🏥",
        queries=["clinic", "klinik", "praktek dokter"],
        description="Medical clinics"
    ),
    "spa": BusinessType(
        key="spa",
        name="Spa / Massage",
        icon="💆",
        queries=["spa", "massage", "pijat", "refleksi"],
        description="Spa and massage services"
    ),
    
    # Automotive
    "gas_station": BusinessType(
        key="gas_station",
        name="Gas Station / SPBU",
        icon="⛽",
        queries=["gas station", "spbu", "pom bensin"],
        description="Gas stations"
    ),
    "car_wash": BusinessType(
        key="car_wash",
        name="Car Wash / Cuci Mobil",
        icon="🚗",
        queries=["car wash", "cuci mobil", "salon mobil"],
        description="Car wash services"
    ),
    "workshop": BusinessType(
        key="workshop",
        name="Auto Workshop / Bengkel Mobil",
        icon="🔩",
        queries=["auto workshop", "bengkel mobil", "service mobil"],
        description="Automotive workshops"
    ),
    
    # Education
    "course": BusinessType(
        key="course",
        name="Course / Bimbel",
        icon="📖",
        queries=["course", "bimbel", "les", "training"],
        description="Educational courses and tutoring"
    ),
    "language_school": BusinessType(
        key="language_school",
        name="Language School",
        icon="🗣️",
        queries=["language school", "kursus bahasa", "english course"],
        description="Language schools"
    ),
    
    # Financial
    "bank": BusinessType(
        key="bank",
        name="Bank / ATM",
        icon="🏦",
        queries=["bank", "atm", "bca", "bni", "mandiri"],
        description="Banks and ATMs"
    ),
    "money_changer": BusinessType(
        key="money_changer",
        name="Money Changer",
        icon="💱",
        queries=["money changer", "currency exchange"],
        description="Money changers"
    ),
    
    # Other
    "travel_agent": BusinessType(
        key="travel_agent",
        name="Travel Agent / Tour",
        icon="✈️",
        queries=["travel agent", "tour", "biro perjalanan"],
        description="Travel agencies"
    ),
    "gym": BusinessType(
        key="gym",
        name="Gym / Fitness",
        icon="💪",
        queries=["gym", "fitness center", "olahraga"],
        description="Gyms and fitness centers"
    ),
    "internet_cafe": BusinessType(
        key="internet_cafe",
        name="Internet Cafe / Warnet",
        icon="🖥️",
        queries=["internet cafe", "warnet", "game online"],
        description="Internet cafes"
    ),
}


# City/Location presets - Major Indonesian cities
CITIES = {
    # Yogyakarta & Central Java
    "yogyakarta": City(
        key="yogyakarta",
        name="Yogyakarta",
        region="DI Yogyakarta",
        queries=["Yogyakarta", "Jogja", "Yogya"]
    ),
    "sleman": City(
        key="sleman",
        name="Sleman",
        region="DI Yogyakarta",
        queries=["Sleman", "Depok", "Mlati"]
    ),
    "bantul": City(
        key="bantul",
        name="Bantul",
        region="DI Yogyakarta",
        queries=["Bantul", "Sewon", "Kasihan"]
    ),
    "semarang": City(
        key="semarang",
        name="Semarang",
        region="Central Java",
        queries=["Semarang"]
    ),
    "solo": City(
        key="solo",
        name="Surakarta (Solo)",
        region="Central Java",
        queries=["Solo", "Surakarta"]
    ),
    "magelang": City(
        key="magelang",
        name="Magelang",
        region="Central Java",
        queries=["Magelang"]
    ),
    
    # Jakarta & Banten
    "jakarta": City(
        key="jakarta",
        name="Jakarta",
        region="DKI Jakarta",
        queries=["Jakarta", "Jakarta Selatan", "Jakarta Barat", "Jakarta Utara", "Jakarta Timur", "Jakarta Pusat"]
    ),
    "tangerang": City(
        key="tangerang",
        name="Tangerang",
        region="Banten",
        queries=["Tangerang", "Tangerang Selatan", "BSD", "Alam Sutera"]
    ),
    "bekasi": City(
        key="bekasi",
        name="Bekasi",
        region="West Java",
        queries=["Bekasi"]
    ),
    "depok": City(
        key="depok",
        name="Depok",
        region="West Java",
        queries=["Depok"]
    ),
    
    # West Java
    "bandung": City(
        key="bandung",
        name="Bandung",
        region="West Java",
        queries=["Bandung"]
    ),
    "bogor": City(
        key="bogor",
        name="Bogor",
        region="West Java",
        queries=["Bogor"]
    ),
    "cimahi": City(
        key="cimahi",
        name="Cimahi",
        region="West Java",
        queries=["Cimahi"]
    ),
    
    # East Java
    "surabaya": City(
        key="surabaya",
        name="Surabaya",
        region="East Java",
        queries=["Surabaya"]
    ),
    "malang": City(
        key="malang",
        name="Malang",
        region="East Java",
        queries=["Malang", "Batu"]
    ),
    "sidoarjo": City(
        key="sidoarjo",
        name="Sidoarjo",
        region="East Java",
        queries=["Sidoarjo"]
    ),
    "gresik": City(
        key="gresik",
        name="Gresik",
        region="East Java",
        queries=["Gresik"]
    ),
    
    # Bali
    "bali": City(
        key="bali",
        name="Bali",
        region="Bali",
        queries=["Bali", "Denpasar", "Kuta", "Ubud", "Sanur"]
    ),
    
    # Sumatra
    "medan": City(
        key="medan",
        name="Medan",
        region="North Sumatra",
        queries=["Medan"]
    ),
    "palembang": City(
        key="palembang",
        name="Palembang",
        region="South Sumatra",
        queries=["Palembang"]
    ),
    "padang": City(
        key="padang",
        name="Padang",
        region="West Sumatra",
        queries=["Padang"]
    ),
    "pekanbaru": City(
        key="pekanbaru",
        name="Pekanbaru",
        region="Riau",
        queries=["Pekanbaru"]
    ),
    "batam": City(
        key="batam",
        name="Batam",
        region="Riau Islands",
        queries=["Batam"]
    ),
    "bandar_lampung": City(
        key="bandar_lampung",
        name="Bandar Lampung",
        region="Lampung",
        queries=["Bandar Lampung"]
    ),
    
    # Sulawesi
    "makassar": City(
        key="makassar",
        name="Makassar",
        region="South Sulawesi",
        queries=["Makassar"]
    ),
    "manado": City(
        key="manado",
        name="Manado",
        region="North Sulawesi",
        queries=["Manado"]
    ),
    
    # Kalimantan
    "pontianak": City(
        key="pontianak",
        name="Pontianak",
        region="West Kalimantan",
        queries=["Pontianak"]
    ),
    "banjarmasin": City(
        key="banjarmasin",
        name="Banjarmasin",
        region="South Kalimantan",
        queries=["Banjarmasin"]
    ),
    "balikpapan": City(
        key="balikpapan",
        name="Balikpapan",
        region="East Kalimantan",
        queries=["Balikpapan"]
    ),
    "samarinda": City(
        key="samarinda",
        name="Samarinda",
        region="East Kalimantan",
        queries=["Samarinda"]
    ),
}


def get_business_type(key: str) -> Optional[BusinessType]:
    """Get a business type by key."""
    return BUSINESS_TYPES.get(key)


def get_city(key: str) -> Optional[City]:
    """Get a city by key."""
    return CITIES.get(key)


def get_business_types_by_category() -> dict:
    """Group business types by category."""
    categories = {
        "Food & Beverage": ["restaurant", "cafe", "warung", "bakery", "fast_food"],
        "Retail": ["retail_store", "minimarket", "supermarket", "clothing", "electronics", "bookstore"],
        "Services": ["laundry", "salon", "repair", "printing", "tailor"],
        "Hospitality": ["hotel", "homestay"],
        "Health": ["pharmacy", "clinic", "spa"],
        "Automotive": ["gas_station", "car_wash", "workshop"],
        "Education": ["course", "language_school"],
        "Financial": ["bank", "money_changer"],
        "Other": ["travel_agent", "gym", "internet_cafe"],
    }
    
    result = {}
    for category, keys in categories.items():
        result[category] = [BUSINESS_TYPES[k] for k in keys if k in BUSINESS_TYPES]
    
    return result


def get_cities_by_region() -> dict:
    """Group cities by region."""
    regions = {}
    for city in CITIES.values():
        if city.region not in regions:
            regions[city.region] = []
        regions[city.region].append(city)
    
    return regions
