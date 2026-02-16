# AGENTS.md - Guidelines for AI Coding Agents

## Commands

### Testing
```bash
# Run all tests
pytest

# Run single test
pytest tests/test_models.py::TestBusiness::test_business_creation -v

# Run by marker
pytest -m unit              # Fast unit tests
pytest -m slow              # Slow/integration tests  
pytest -m "not slow"        # Exclude slow tests

# Run specific test file
pytest tests/test_database.py -v

# Run with coverage
pytest --cov=gmaps_scraper --cov-report=term-missing

# Debug test
pytest --pdb
```

### Code Quality
```bash
# Format code
ruff format .

# Check linting
ruff check .

# Fix linting issues
ruff check . --fix

# Type checking
mypy src/gmaps_scraper
```

### Running the App
```bash
# Interactive CLI
gmaps

# Specific commands
gmaps --command interactive
gmaps --command quick
gmaps --command stats

# Or via Python
python -m gmaps_scraper.cli
```

## Code Style Guidelines

### Imports
- Group imports: stdlib → third-party → local
- Use absolute imports within package
- Sort with ruff (isort rules)
- Example:
```python
import json
from datetime import datetime
from typing import List, Optional

import click
from pydantic import BaseModel, Field

from .models import Business, SearchConfig
```

### Formatting
- Line length: 100 characters
- Double quotes for strings
- 4 spaces indentation
- PEP 8 naming: `snake_case` for functions/variables, `PascalCase` for classes

### Types
- Use type hints for all function signatures
- Use `Optional[T]` for nullable types
- Use `List[T]` instead of `list[T]` (Python 3.9 compatible)
- mypy strict mode enabled (`disallow_untyped_defs = true`)

### Naming Conventions
- Classes: `PascalCase` (e.g., `GoogleMapsScraper`, `Business`)
- Functions/variables: `snake_case` (e.g., `search_config`, `save_business`)
- Constants: `UPPER_SNAKE_CASE` (e.g., `DEFAULT_DB_PATH`)
- Private methods: `_leading_underscore`

### Error Handling
- Use specific exceptions, not bare `except:`
- Log errors with rich console output: `console.print(f"[red]Error: {e}[/red]")`
- Return error info in result models
- Example:
```python
try:
    result = operation()
except ValueError as e:
    console.print(f"[red]Invalid input: {e}[/red]")
    return SearchResult(error=str(e))
```

### Architecture
- **Models**: Pydantic models in `models.py` for all data structures
- **Database**: SQLite with context managers (`@contextmanager`)
- **Scraper**: Playwright-based with sync API
- **CLI**: Click commands with questionary for interactive prompts
- **Tests**: pytest with fixtures in `conftest.py`

### Testing
- Mark tests: `@pytest.mark.unit`, `@pytest.mark.slow`, `@pytest.mark.integration`
- Use fixtures for common test data
- Mock external dependencies (Playwright, DB)
- Test file naming: `test_*.py`

### Documentation
- Module-level docstrings
- Class docstrings
- Function docstrings for public APIs
- Comments for complex logic only

## Project Structure
```
src/gmaps_scraper/
├── __init__.py      # Package init
├── models.py        # Pydantic models
├── database.py      # SQLite operations
├── scraper.py       # Playwright scraper
├── presets.py       # Business/city presets
└── cli.py           # Click CLI interface

tests/
├── conftest.py      # Shared fixtures
├── test_models.py   # Model tests
├── test_database.py # Database tests
├── test_scraper.py  # Scraper tests
├── test_presets.py  # Preset tests
└── test_cli.py      # CLI tests
```

## Key Dependencies
- `pydantic` - Data validation
- `playwright` - Browser automation  
- `click` - CLI framework
- `questionary` - Interactive prompts
- `rich` - Console output
- `pytest` + `pytest-mock` - Testing
- `ruff` - Linting/formatting
- `mypy` - Type checking
