# 🗺️ Google Maps Business Scraper

Interactive CLI tool for scraping business listings from Google Maps. Built for door-to-door marketing lead generation (like for Mitrachat!).

## ✨ Features

- 🎯 **Interactive Prompts** - No need to remember commands, just follow the prompts
- 🏪 **Business Type Presets** - 30+ business types organized by category
- 🌏 **City Presets** - Major Indonesian cities with region grouping
- ✅ **Multi-Select** - Choose multiple business types and cities at once
- 💾 **SQLite Database** - Store and manage all your leads locally
- 📊 **Contact Tracking** - Track your marketing progress
- 📤 **CSV Export** - Export all business columns for further processing
- 🔍 **No API Key Needed** - Uses Playwright headless browser

## 🚀 Quick Start with uv

[uv](https://github.com/astral-sh/uv) is a fast Python package manager and virtual environment manager.

### 1. Install uv (if not already installed)

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Or on Windows:

```powershell
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
```

### 2. Clone/Navigate to the project

```bash
cd gmaps-scraper
```

### 3. Create virtual environment and install dependencies

```bash
# Create virtual environment
uv venv

# Activate virtual environment
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
uv pip install -e .

# Install Playwright browsers
playwright install chromium
```

### 4. Run the interactive CLI

```bash
# Interactive menu
gmaps

# Or run specific commands
gmaps --command interactive
gmaps --command quick
gmaps --command stats
```

## 📖 Usage Guide

### Interactive Search (Recommended)

The interactive search guides you through:

1. **Select Business Types** - Choose from 30+ presets or enter custom query
2. **Select Locations** - Choose from major Indonesian cities or enter custom
3. **Configure Options** - Set max results, rating filter, headless mode
4. **Confirm & Run** - Review and start scraping

```bash
gmaps
# Then select "🔍 Interactive Search (Multi-select)"
```

### Quick Search

For a faster single search:

```bash
gmaps
# Then select "⚡ Quick Search"
```

### List & Filter Businesses

View and filter your saved leads:

```bash
gmaps
# Then select "📋 List Businesses"
```

Filter options:

- By contact status (not_contacted, contacted, interested, etc.)
- By category
- By location
- Search by name/address

### Update Contact Status

Track your door-to-door marketing progress:

```bash
gmaps
# Then select "✏️ Update Business"
```

Status options:

- 🔘 Not Contacted
- 📞 Contacted
- ✅ Interested
- ❌ Not Interested
- 📅 Callback

### View Statistics

```bash
gmaps
# Then select "📊 Statistics"
```

### Export Data

```bash
gmaps
# Then select "📤 Export Data"
```

Exports are written as CSV and include all fields in the `Business` model.

## 💾 Default Data Location

- Default database path: `~/.gmaps-scrape-config/gmaps_businesses.db`
- Override anytime with: `gmaps --db-path /path/to/custom.db`

This default also applies when running the compiled binary.

## 📦 Build Single Binary (PyInstaller)

Use the provided helper script:

```bash
bash scripts/build_binary.sh
```

Output binary:

- `dist/gmaps`

### Playwright browser bundling

By default, the build script bundles Chromium into the binary payload.

If you want a smaller binary and install browser later, disable bundling:

```bash
BUNDLE_PLAYWRIGHT=0 bash scripts/build_binary.sh
```

When bundled, runtime auto-detects the packaged browser path in frozen mode.

## 🏪 Business Type Presets

### Food & Beverage

| Icon | Name       | Queries                  |
| ---- | ---------- | ------------------------ |
| 🍽️   | Restaurant | restaurant, restoran     |
| ☕   | Cafe       | cafe, coffee shop, kopi  |
| 🍜   | Warung     | warung, warteg, nasi     |
| 🥐   | Bakery     | bakery, roti, kue        |
| 🍔   | Fast Food  | fast food, fried chicken |

### Retail

| Icon | Name         | Queries                  |
| ---- | ------------ | ------------------------ |
| 🛍️   | Retail Store | toko, retail store       |
| 🏪   | Minimarket   | minimarket, alfamart     |
| 🛒   | Supermarket  | supermarket, grocery     |
| 👕   | Clothing     | clothing, butik, fashion |
| 📱   | Electronics  | electronics, gadget      |
| 📚   | Bookstore    | bookstore, stationery    |

### Services

| Icon | Name     | Queries            |
| ---- | -------- | ------------------ |
| 🧺   | Laundry  | laundry, dry clean |
| 💇   | Salon    | salon, barbershop  |
| 🔧   | Repair   | repair, bengkel    |
| 🖨️   | Printing | printing, fotocopy |
| 🪡   | Tailor   | tailor, penjahit   |

### And more...

- 🏨 Hospitality: Hotel, Homestay
- 💊 Health: Pharmacy, Clinic, Spa
- ⛽ Automotive: Gas Station, Car Wash, Workshop
- 📖 Education: Course, Language School
- 🏦 Financial: Bank, Money Changer
- ✈️ Other: Travel Agent, Gym, Internet Cafe

## 🌏 City Presets

### DI Yogyakarta

- Yogyakarta, Sleman, Bantul

### Central Java

- Semarang, Solo, Magelang

### DKI Jakarta

- Jakarta (all areas)

### West Java

- Bandung, Bogor, Bekasi, Depok, Cimahi, Tangerang

### East Java

- Surabaya, Malang, Sidoarjo, Gresik

### And more...

- Bali, Medan, Palembang, Padang, Pekanbaru, Batam
- Makassar, Manado, Pontianak, Banjarmasin, Balikpapan

## 💾 Database Schema

### Businesses Table

| Field          | Description                                                    |
| -------------- | -------------------------------------------------------------- |
| id             | Primary key                                                    |
| name           | Business name                                                  |
| address        | Full address                                                   |
| phone          | Phone number                                                   |
| website        | Website URL                                                    |
| rating         | Google rating (1-5)                                            |
| review_count   | Number of reviews                                              |
| category       | Business category                                              |
| contact_status | not_contacted, contacted, interested, not_interested, callback |
| notes          | Marketing notes                                                |

## 🎯 Mitrachat Marketing Workflow

```bash
# 1. Start the interactive search
gmaps

# 2. Select relevant business types:
#    - Retail Store 🛍️
#    - Restaurant 🍽️
#    - Cafe ☕
#    - Warung 🍜
#    - etc.

# 3. Select your target cities:
#    - Yogyakarta
#    - Sleman
#    - Bantul

# 4. Configure and run

# 5. View your leads
gmaps --command list

# 6. Export for field team
gmaps --command export
# Enter filename: mitrachat_leads_yogyakarta.json

# 7. After visiting, update status
gmaps --command update
```

## 🧪 Testing

The project includes comprehensive unit tests using pytest.

### Install Test Dependencies

```bash
uv pip install -e ".[dev]"
```

### Run All Tests

```bash
# Run all tests
pytest

# Run with coverage report
pytest --cov=gmaps_scraper --cov-report=term-missing

# Run only unit tests (fast)
pytest -m unit

# Run only slow/integration tests
pytest -m slow

# Exclude slow tests
pytest -m "not slow"

# Run specific test file
pytest tests/test_models.py
pytest tests/test_database.py
pytest tests/test_presets.py
pytest tests/test_scraper.py
pytest tests/test_cli.py

# Run with verbose output
pytest -v

# Run with debugging
pytest --pdb
```

### Test Structure

```
tests/
├── conftest.py          # Shared fixtures
├── test_models.py       # Tests for data models
├── test_database.py     # Tests for database operations
├── test_presets.py      # Tests for business type and city presets
├── test_scraper.py      # Tests for scraper functionality
└── test_cli.py          # Tests for CLI commands
```

### Test Coverage

The test suite covers:

- **Models**: Business, SearchConfig, SearchResult validation and serialization
- **Database**: CRUD operations, search filters, statistics, export/import
- **Presets**: Business types (31 presets), cities (30 presets), categorization
- **Scraper**: Configuration, filtering, error handling
- **CLI**: Command structure, menu options, integration

## 🔧 Development

```bash
# Install in development mode
uv pip install -e ".[dev]"

# Run tests
pytest

# Format code
ruff format .

# Lint
ruff check .

# Type checking
mypy src/gmaps_scraper
```

## ⚠️ Notes

- The scraper includes delays to be respectful to Google's servers
- Some businesses may have incomplete information
- Google may occasionally detect automation - if this happens, wait a while before retrying
- Always comply with local laws regarding data collection and marketing

## 📄 License

For educational and marketing research purposes. Use responsibly.

---

**Happy scraping for Mitrachat! 🚀**
