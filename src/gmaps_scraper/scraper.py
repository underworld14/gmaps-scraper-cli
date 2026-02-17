"""
Google Maps scraper using Playwright headless browser.
Rewritten with modern selectors and proper error handling.
"""

import re
import time
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict, List, Optional
from urllib.parse import quote

from playwright.sync_api import sync_playwright, Page, TimeoutError as PlaywrightTimeout
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

from .models import Business, SearchConfig, SearchResult

console = Console()


class GoogleMapsScraper:
    """Scraper for Google Maps business listings - Rewritten with modern selectors."""

    def __init__(self, config: SearchConfig):
        self.config = config
        self.search_id = str(uuid.uuid4())[:8]
        self.businesses: List[Business] = []
        self.extraction_errors: List[dict] = []

    def scrape(self) -> SearchResult:
        """Execute the scraping operation."""
        start_time = time.time()

        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(
                    headless=self.config.headless, slow_mo=self.config.slow_mo
                )

                context = browser.new_context(
                    viewport={"width": 1920, "height": 1080},
                    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                )

                page = context.new_page()

                try:
                    self._search_maps(page)
                    self._extract_businesses(page)
                except KeyboardInterrupt:
                    # Re-raise to allow graceful shutdown
                    raise
                except PlaywrightTimeout as e:
                    console.print(f"[red]Timeout error: {e}[/red]")
                    return SearchResult(
                        search_id=self.search_id,
                        config=self.config,
                        businesses=self.businesses,
                        total_found=len(self.businesses),
                        search_duration_seconds=time.time() - start_time,
                        error=f"Timeout: {e}",
                    )
                except Exception as e:
                    console.print(f"[red]Error during scraping: {e}[/red]")
                    return SearchResult(
                        search_id=self.search_id,
                        config=self.config,
                        businesses=self.businesses,
                        total_found=len(self.businesses),
                        search_duration_seconds=time.time() - start_time,
                        error=str(e),
                    )
                finally:
                    browser.close()

            duration = time.time() - start_time

            return SearchResult(
                search_id=self.search_id,
                config=self.config,
                businesses=self.businesses,
                total_found=len(self.businesses),
                search_duration_seconds=duration,
            )

        except KeyboardInterrupt:
            # Allow Ctrl+C to stop the scraper
            raise
        except Exception as e:
            return SearchResult(
                search_id=self.search_id,
                config=self.config,
                businesses=self.businesses,
                total_found=len(self.businesses),
                search_duration_seconds=time.time() - start_time,
                error=str(e),
            )

    def _search_maps(self, page: Page):
        """Navigate to Google Maps and perform search."""
        search_query = f"{self.config.query} in {self.config.location}"
        encoded_query = quote(search_query)

        url = f"https://www.google.com/maps/search/{encoded_query}"

        console.print(f"[blue]Navigating to Google Maps...[/blue]")
        console.print(f"[dim]Search: {search_query}[/dim]")

        page.goto(url, timeout=self.config.timeout, wait_until="domcontentloaded")

        # Wait for results to load using modern selector
        try:
            page.wait_for_selector("div[role='feed']", timeout=20000)
            console.print("[green]✓ Results loaded[/green]")
        except PlaywrightTimeout:
            console.print("[yellow]⚠ Warning: Results took longer to load[/yellow]")

        # Additional wait for dynamic content
        time.sleep(2)

    def _extract_businesses(self, page: Page):
        """Extract business listings from the page using modern selectors."""
        console.print(f"[blue]Extracting businesses...[/blue]")

        # Modern approach: query place links directly
        # These contain the business name in aria-label and open the side panel when clicked
        place_links = page.query_selector_all("a[href*='place']")

        # Deduplicate by href
        seen_hrefs = set()
        business_cards = []
        for link in place_links:
            href = link.get_attribute("href")
            if href and href not in seen_hrefs:
                seen_hrefs.add(href)
                business_cards.append(link)

        if not business_cards:
            # Fallback: try feed container
            console.print("[yellow]⚠ No place links found, trying feed container...[/yellow]")
            business_cards = page.query_selector_all("div[role='feed'] > div")

        if not business_cards:
            console.print("[red]✗ No business cards found[/red]")
            return

        console.print(f"[green]✓ Found {len(business_cards)} potential business cards[/green]")

        # Limit to max_results
        business_cards = business_cards[: self.config.max_results]

        successful_extractions = 0
        failed_extractions = 0

        with Progress(
            SpinnerColumn(), TextColumn("[progress.description]{task.description}"), console=console
        ) as progress:
            task = progress.add_task(
                f"[cyan]Scraping {len(business_cards)} businesses...", total=len(business_cards)
            )

            for idx, card in enumerate(business_cards):
                try:
                    business = self._extract_business_details(page, card, idx)
                    if business and business.name:
                        if self._passes_filters(business):
                            self.businesses.append(business)
                            successful_extractions += 1
                            progress.update(task, description=f"[green]✓ {business.name[:40]}...")
                    else:
                        failed_extractions += 1

                except Exception as e:
                    failed_extractions += 1
                    self.extraction_errors.append(
                        {"index": idx, "error": str(e), "type": type(e).__name__}
                    )
                    progress.update(task, description=f"[red]✗ Card {idx} failed: {str(e)[:50]}")

                progress.advance(task)
                time.sleep(0.3)  # Reduced delay

        # Print summary
        if successful_extractions > 0:
            console.print(
                f"[green]✓ Successfully extracted {successful_extractions} businesses[/green]"
            )
        if failed_extractions > 0:
            console.print(f"[yellow]⚠ Failed to extract {failed_extractions} businesses[/yellow]")
            if len(self.extraction_errors) > 0:
                console.print(f"[dim]First error: {self.extraction_errors[0]['error'][:100]}[/dim]")

    def _is_valid_name(self, name: str) -> bool:
        """Check if extracted text is a valid business name (not header/placeholder)."""
        if not name or len(name) < 2:
            return False

        # Dynamic invalid patterns - headers, placeholders, UI text
        invalid_patterns = [
            "hasil",
            "results",
            "result",
            "tarik untuk",
            "swipe to",
            "drag to",
            "google maps",
            "peta google",
            "cari",
            "search",
            "semua",
            "all",
            "filter",
            "urutkan",
            "sort",
        ]

        name_lower = name.lower()
        for pattern in invalid_patterns:
            if pattern in name_lower:
                return False

        # Should not be just numbers or symbols
        if re.match(r"^[\d\W]+$", name):
            return False

        return True

    def _is_valid_category(self, category: str) -> bool:
        """Check if extracted text is a valid category."""
        if not category or len(category) < 3 or len(category) > 50:
            return False

        invalid_patterns = [
            "http",
            "www.",
            "tel:",
            "+62",
            "0",
            "jalan",
            "jl.",
            "street",
            "no.",
            "rt",
            "rw",
            "bintang",
            "star",
            "ulasan",
            "review",
            "hasil",
            "results",
            "tarik untuk",
            "swipe",
            "buka",
            "tutup",
            "open",
            "close",
            "jam",
            "hours",
        ]

        cat_lower = category.lower()
        for pattern in invalid_patterns:
            if pattern in cat_lower:
                return False

        return True

    def _extract_business_details(self, page: Page, card, index: int) -> Optional[Business]:
        """Extract details from a single business card with modern selectors."""
        debug_info = {"index": index, "attempts": []}

        try:
            # The card is now the place link itself (a[href*='place'])
            # Get business name from aria-label BEFORE clicking
            aria_name = card.get_attribute("aria-label")
            debug_info["attempts"].append({"source": "aria-label", "value": aria_name})

            # Scroll and click
            click_success = False
            for _ in range(3):
                try:
                    card.scroll_into_view_if_needed()
                    time.sleep(0.3)
                    card.click(timeout=5000)
                    click_success = True
                    break
                except Exception:
                    try:
                        page.evaluate("(element) => element.click()", card)
                        click_success = True
                        break
                    except Exception:
                        time.sleep(0.5)

            if not click_success:
                debug_info["error"] = "Failed to click element"
                return None

            # Wait for side panel to load
            time.sleep(1.0)

            # Get the side panel (main content area on the right)
            panel = page.query_selector("[role='main']")
            if not panel:
                # If panel not found, skip extraction for this business
                console.print(f"[yellow]⚠ Panel not found for card {index}, skipping...[/yellow]")
                return None

            # === EXTRACT NAME (from multiple sources) ===
            name = None
            name_sources = []

            # Source 1: aria-label from the clicked card (most reliable)
            if self._is_valid_name(aria_name):
                name = aria_name.strip()
                name_sources.append("aria-label")

            # Source 2: h1 within the panel context
            if not name:
                h1_elem = panel.query_selector("h1")
                if h1_elem:
                    h1_text = h1_elem.inner_text().strip()
                    debug_info["attempts"].append({"source": "panel h1", "value": h1_text})
                    if self._is_valid_name(h1_text):
                        name = h1_text
                        name_sources.append("panel h1")

            # Source 3: Look for title in panel
            if not name:
                title_selectors = [
                    "h1",
                    "[data-test-id='title']",
                    "div:first-child h1",
                ]
                for sel in title_selectors:
                    elem = panel.query_selector(sel)
                    if elem:
                        text = elem.inner_text().strip()
                        debug_info["attempts"].append({"source": sel, "value": text})
                        if self._is_valid_name(text):
                            name = text
                            name_sources.append(sel)
                            break

            if not name:
                debug_info["error"] = f"No valid name found. Attempted: {debug_info['attempts']}"
                console.print(f"[yellow]DEBUG Card {index}: {debug_info['error']}[/yellow]")
                return None

            # Create business object
            business = Business(
                name=name, search_query=self.config.query, location_searched=self.config.location
            )

            # Extract address and phone from side panel actions/details
            business.address = self._extract_address_from_panel(panel)
            business.phone = self._extract_phone_from_panel(panel)

            # Extract website
            website_selectors = [
                "a[data-item-id*='authority']",
                "a[aria-label*='website']",
            ]

            for selector in website_selectors:
                elems = panel.query_selector_all(selector)
                for elem in elems:
                    href = elem.get_attribute("href")
                    if href and "google.com" not in href and "maps" not in href:
                        text = elem.inner_text()
                        if text and ("website" in text.lower() or "." in href):
                            business.website = href
                            break
                if business.website:
                    break

            # Extract rating
            # Look for aria-label containing rating info
            rating_selectors = [
                "span[role='img']",
                "button[aria-label*='bintang']",
                "button[aria-label*='star']",
            ]

            for selector in rating_selectors:
                elems = panel.query_selector_all(selector)
                for elem in elems:
                    try:
                        aria = elem.get_attribute("aria-label")
                        text = elem.inner_text()

                        # Try to extract rating from aria-label or text
                        source = aria or text or ""
                        match = re.search(r"(\d+[.,]?\d*)", source.replace(",", "."))
                        if match:
                            rating = float(match.group(1))
                            if 1 <= rating <= 5:
                                business.rating = rating
                                break
                    except (TypeError, ValueError):
                        continue
                if business.rating:
                    break

            # Extract review count
            review_selectors = [
                "button[aria-label*='review']",
                "button[aria-label*='ulasan']",
                "span[aria-label*='review']",
            ]

            for selector in review_selectors:
                elem = panel.query_selector(selector)
                if elem:
                    text = elem.inner_text() or elem.get_attribute("aria-label") or ""
                    # Match numbers before review/ulasan
                    match = re.search(r"(\d+[.,]?\d*)\s*(?:review|ulasan)", text.lower())
                    if match:
                        count_str = match.group(1).replace(",", "").replace(".", "")
                        try:
                            business.review_count = int(count_str)
                            break
                        except ValueError:
                            pass

            # Extract category - look for business type patterns in panel text
            # Get all text from panel and search for common business type keywords
            try:
                panel_text = panel.inner_text()

                # Common business type keywords (Indonesian and English)
                business_types = [
                    # Food & Beverage
                    r"Restoran|Restaurant|Cafe|Kedai|Warung|Bakery|Kue|Fast Food",
                    # Retail
                    r"Toko|Store|Minimarket|Supermarket|Grocery|Retail|Boutique|Fashion|Elektronik|Electronics|Gadget|Bookstore|Stationery",
                    # Services
                    r"Laundry|Salon|Barbershop|Bengkel|Repair|Printing|Fotocopy|Tailor|Penjahit",
                    # Hospitality
                    r"Hotel|Homestay|Penginapan",
                    # Health
                    r"Apotek|Pharmacy|Klinik|Clinic|Spa",
                    # Automotive
                    r"Pom Bensin|Gas Station|Cuci Mobil|Car Wash|Showroom",
                    # Education
                    r"Bimbel|Kursus|Course|Sekolah|School",
                    # Financial
                    r"Bank|Money Changer",
                    # Other
                    r"Travel|Agent|Tour|Gym|Fitness|Internet|Warnet",
                ]

                for pattern in business_types:
                    match = re.search(pattern, panel_text, re.IGNORECASE)
                    if match:
                        business.category = match.group(0).strip()
                        break

                # If no match found, try to extract from first meaningful span
                if not business.category:
                    spans = panel.query_selector_all("span")
                    for span in spans[:10]:
                        text = span.inner_text().strip()
                        if (
                            3 < len(text) < 30
                            and not any(char.isdigit() for char in text)
                            and not any(
                                bad in text.lower()
                                for bad in [
                                    "rating",
                                    "harga",
                                    "price",
                                    "jam",
                                    "buka",
                                    "tutup",
                                    "filter",
                                    "semua",
                                ]
                            )
                        ):
                            business.category = text
                            break

            except Exception:
                pass  # Category is optional

            # Fallback: look for category-like text patterns
            if not business.category:
                all_spans = panel.query_selector_all("span, div")
                for elem in all_spans[:20]:
                    try:
                        text = elem.inner_text().strip()
                        # Category indicators: short text without numbers/price indicators
                        if (
                            3 <= len(text) <= 35
                            and not any(char.isdigit() for char in text)
                            and text not in ["Buka", "Tutup", "Open", "Close"]
                            and "Rp" not in text
                            and "harga" not in text.lower()
                            and "price" not in text.lower()
                        ):
                            business.category = text
                            break
                    except Exception:
                        continue

            # Get Google Maps URL
            business.google_maps_url = page.url

            # Extract coordinates from URL
            coord_match = re.search(r"!3d(-?\d+\.\d+)!4d(-?\d+\.\d+)", page.url)
            if coord_match:
                business.latitude = float(coord_match.group(1))
                business.longitude = float(coord_match.group(2))

            return business

        except Exception as e:
            # Log error with debug info
            debug_info["exception"] = str(e)
            console.print(f"[yellow]DEBUG Card {index} FAILED: {debug_info}[/yellow]")
            return None

    def _passes_filters(self, business: Business) -> bool:
        """Check if business passes configured filters."""
        if self.config.min_rating and business.rating:
            if business.rating < self.config.min_rating:
                return False
        return True

    def _extract_address_from_panel(self, panel) -> Optional[str]:
        """Extract address text from a Maps details panel."""
        address_selectors = [
            "button[data-item-id='address']",
            "button[data-item-id*='address']",
            "[data-item-id='address']",
            "[aria-label*='Address']",
            "[aria-label*='Alamat']",
        ]

        for selector in address_selectors:
            elems = panel.query_selector_all(selector)
            for elem in elems:
                candidates = [
                    elem.inner_text() or "",
                    elem.get_attribute("aria-label") or "",
                    elem.get_attribute("data-item-id") or "",
                ]
                for candidate in candidates:
                    cleaned = self._clean_address(candidate)
                    if cleaned:
                        return cleaned

        return None

    def _extract_phone_from_panel(self, panel) -> Optional[str]:
        """Extract phone text from a Maps details panel."""
        phone_selectors = [
            "button[data-item-id^='phone:tel:']",
            "button[data-item-id*='phone']",
            "[data-item-id^='phone:']",
            "a[href^='tel:']",
            "[aria-label*='Phone']",
            "[aria-label*='Telepon']",
            "[aria-label*='Telp']",
        ]

        for selector in phone_selectors:
            elems = panel.query_selector_all(selector)
            for elem in elems:
                candidates = [
                    elem.get_attribute("href") or "",
                    elem.get_attribute("data-item-id") or "",
                    elem.get_attribute("aria-label") or "",
                    elem.inner_text() or "",
                ]
                for candidate in candidates:
                    phone = self._extract_phone_candidate(candidate)
                    if phone:
                        return phone

        return None

    def _clean_address(self, raw_value: str) -> Optional[str]:
        """Normalize and validate raw address text."""
        if not raw_value:
            return None

        normalized = " ".join(raw_value.strip().split())
        normalized = re.sub(r"^[\ue0c0-\ue0c5\s]+", "", normalized)
        normalized = re.sub(r"^(?:address|alamat)\s*[:\-]?\s*", "", normalized, flags=re.IGNORECASE)

        if normalized.lower() in {"address", "alamat"}:
            return None
        if len(normalized) < 8:
            return None

        return normalized[:200]

    def _extract_phone_candidate(self, raw_value: str) -> Optional[str]:
        """Parse a possible phone source and return a cleaned number when valid."""
        if not raw_value:
            return None

        candidate = raw_value.strip()

        tel_match = re.search(r"tel:([^\s]+)", candidate, flags=re.IGNORECASE)
        if tel_match:
            cleaned_tel = self._clean_phone(tel_match.group(1))
            if len(cleaned_tel) >= 8:
                return cleaned_tel

        normalized = re.sub(
            r"^(?:phone|telepon|telp)\s*[:\-]?\s*", "", candidate, flags=re.IGNORECASE
        )
        number_match = re.search(r"\+?\d[\d\s\-()]{6,}\d", normalized)
        if not number_match:
            return None

        cleaned = self._clean_phone(number_match.group(0))
        return cleaned if len(cleaned) >= 8 else None

    def _clean_phone(self, phone: str) -> str:
        """Clean and format phone number."""
        cleaned = re.sub(r"[^\d\+\-\s]", "", phone)
        return cleaned.strip()


class BulkScraper:
    """Scraper for multiple search queries."""

    def __init__(self, configs: List[SearchConfig], max_workers: Optional[int] = None):
        self.configs = configs
        self.results: List[SearchResult] = []
        self.max_workers = max_workers

    def _run_single_search(self, index: int, config: SearchConfig):
        """Run a single search and return index + result for stable ordering."""
        console.print(f"\n[bold blue]Starting search: {config.query} in {config.location}[/bold blue]")
        scraper = GoogleMapsScraper(config)
        result = scraper.scrape()

        if result.error:
            console.print(f"[red]Search failed: {result.error}[/red]")
        else:
            console.print(f"[green]Found {result.total_found} businesses[/green]")

        return index, result

    def scrape_all(self) -> List[SearchResult]:
        """Scrape all configured searches."""
        if not self.configs:
            return self.results

        results_by_index: Dict[int, SearchResult] = {}
        worker_count = self.max_workers or min(6, len(self.configs))
        with ThreadPoolExecutor(max_workers=worker_count) as executor:
            futures = [
                executor.submit(self._run_single_search, index, config)
                for index, config in enumerate(self.configs)
            ]

            for future in as_completed(futures):
                index, result = future.result()
                results_by_index[index] = result

        self.results = [results_by_index[i] for i in sorted(results_by_index.keys())]
        return self.results
