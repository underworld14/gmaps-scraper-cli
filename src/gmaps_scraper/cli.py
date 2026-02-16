#!/usr/bin/env python3
"""
Interactive Google Maps Business Scraper CLI
"""

import json
import os
import re
import sys
from pathlib import Path
from typing import List, Optional
from urllib.parse import urlparse

import click
import questionary
from questionary import Choice, Separator
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import box
from rich.align import Align

from .models import Business, SearchConfig
from .database import Database
from .scraper import GoogleMapsScraper, BulkScraper
from .presets import (
    BUSINESS_TYPES,
    CITIES,
    get_business_types_by_category,
    get_cities_by_region,
    BusinessType,
    City,
)

console = Console()
DEFAULT_DB_PATH = "gmaps_businesses.db"


def _calculate_total_searches(business_types: List[BusinessType], cities: List[City]) -> int:
    """Calculate total searches using up to 2 query variants per business type."""
    total_queries = sum(len(bt.queries[:2]) for bt in business_types)
    return total_queries * len(cities)


def _build_search_configs(
    business_types: List[BusinessType], cities: List[City], options: dict
) -> List[SearchConfig]:
    """Build search configurations for all selected business type/city combinations."""
    configs: List[SearchConfig] = []
    for bt in business_types:
        for city in cities:
            for query in bt.queries[:2]:  # Use first 2 queries per business type
                configs.append(
                    SearchConfig(
                        query=query,
                        location=city.queries[0],  # Use primary query for city
                        max_results=options["max_results"],
                        min_rating=options["min_rating"],
                        headless=options["headless"],
                    )
                )
    return configs


def print_header():
    """Print the application header."""
    console.print()
    console.print(
        Panel.fit(
            "[bold cyan]Google Maps Business Scraper[/bold cyan]\n"
            "[dim]Door-to-door marketing lead generator for Mitrachat[/dim]",
            border_style="cyan",
        )
    )
    console.print()


def select_business_types() -> List[BusinessType]:
    """Interactive multi-select for business types."""
    console.print("[bold blue]Step 1: Select Business Types[/bold blue]")
    console.print("[dim]Choose one or more business types to search for[/dim]\n")

    categories = get_business_types_by_category()

    choices = []
    for category, types in categories.items():
        choices.append(Separator(f"--- {category} ---"))
        for bt in types:
            choices.append(Choice(title=f"{bt.icon} {bt.name}", value=bt, checked=False))

    choices.append(Separator("--- Custom ---"))
    choices.append(Choice(title="✏️  Custom query...", value="custom", checked=False))

    selected = questionary.checkbox(
        "Select business types (Space to select, Enter to confirm):",
        choices=choices,
        instruction="Use arrow keys to navigate, Space to select, Enter to confirm",
    ).ask()

    if not selected:
        return []

    result = []
    for item in selected:
        if item == "custom":
            custom = questionary.text(
                "Enter custom search query:",
                validate=lambda x: len(x) > 0 or "Query cannot be empty",
            ).ask()
            if custom:
                result.append(
                    BusinessType(
                        key="custom",
                        name=custom,
                        icon="🔍",
                        queries=[custom],
                        description="Custom search",
                    )
                )
        elif isinstance(item, BusinessType):
            result.append(item)

    return result


def select_cities() -> List[City]:
    """Interactive multi-select for cities."""
    console.print("\n[bold blue]Step 2: Select Locations[/bold blue]")
    console.print("[dim]Choose one or more cities to search in[/dim]\n")

    regions = get_cities_by_region()

    choices = []
    for region, cities in sorted(regions.items()):
        choices.append(Separator(f"--- {region} ---"))
        for city in sorted(cities, key=lambda x: x.name):
            choices.append(Choice(title=city.name, value=city, checked=False))

    choices.append(Separator("--- Custom ---"))
    choices.append(Choice(title="✏️  Custom location...", value="custom", checked=False))

    selected = questionary.checkbox(
        "Select cities (Space to select, Enter to confirm):",
        choices=choices,
        instruction="Use arrow keys to navigate, Space to select, Enter to confirm",
    ).ask()

    if not selected:
        return []

    result = []
    for item in selected:
        if item == "custom":
            custom = questionary.text(
                "Enter custom location:",
                validate=lambda x: len(x) > 0 or "Location cannot be empty",
            ).ask()
            if custom:
                result.append(City(key="custom", name=custom, region="Custom", queries=[custom]))
        elif isinstance(item, City):
            result.append(item)

    return result


def configure_search_options() -> dict:
    """Configure additional search options."""
    console.print("\n[bold blue]Step 3: Configure Search Options[/bold blue]\n")

    # Max results
    max_results = questionary.select(
        "Maximum results per search:",
        choices=[
            Choice(title="10 (Quick test)", value=10),
            Choice(title="20 (Recommended)", value=20),
            Choice(title="30 (Thorough)", value=30),
            Choice(title="50 (Comprehensive)", value=50),
        ],
        default=20,
    ).ask()

    # Min rating
    min_rating = questionary.select(
        "Minimum rating filter:",
        choices=[
            Choice(title="Any rating", value=None),
            Choice(title="3.0+", value=3.0),
            Choice(title="3.5+", value=3.5),
            Choice(title="4.0+ (Recommended)", value=4.0),
            Choice(title="4.5+ (Best only)", value=4.5),
        ],
        default=4.0,
    ).ask()

    # Headless mode
    headless = questionary.confirm("Run in headless mode (no browser window)?", default=True).ask()

    return {"max_results": max_results, "min_rating": min_rating, "headless": headless}


def confirm_search(business_types: List[BusinessType], cities: List[City], options: dict) -> bool:
    """Show search summary and confirm."""
    console.print("\n[bold blue]Search Summary[/bold blue]\n")

    table = Table(box=box.ROUNDED)
    table.add_column("Setting", style="cyan")
    table.add_column("Value", style="green")

    bt_names = ", ".join([f"{bt.icon} {bt.name}" for bt in business_types[:3]])
    if len(business_types) > 3:
        bt_names += f" (+{len(business_types) - 3} more)"
    table.add_row("Business Types", bt_names)

    city_names = ", ".join([c.name for c in cities[:3]])
    if len(cities) > 3:
        city_names += f" (+{len(cities) - 3} more)"
    table.add_row("Locations", city_names)

    table.add_row("Max Results", str(options["max_results"]))
    table.add_row("Min Rating", str(options["min_rating"]) if options["min_rating"] else "Any")
    table.add_row("Headless Mode", "Yes" if options["headless"] else "No")
    table.add_row("Total Searches", str(_calculate_total_searches(business_types, cities)))

    console.print(table)
    console.print()

    return questionary.confirm("Start scraping?", default=True).ask()


def run_scrape(db: Database, business_types: List[BusinessType], cities: List[City], options: dict):
    """Run the scraping operation."""
    configs = _build_search_configs(business_types, cities, options)

    console.print(f"\n[bold green]Starting {len(configs)} searches...[/bold green]\n")

    bulk_scraper = BulkScraper(configs)
    results = bulk_scraper.scrape_all()

    # Save results
    total_saved = 0
    for result in results:
        if result.businesses:
            db.save_search_result(result)
            saved = db.save_businesses(result.businesses)
            total_saved += saved

    console.print(f"\n[bold green]✓ Total businesses saved: {total_saved}[/bold green]")

    return total_saved


def interactive_search(db: Database):
    """Run interactive search flow."""
    print_header()

    # Step 1: Select business types
    business_types = select_business_types()
    if not business_types:
        console.print("[yellow]No business types selected. Exiting.[/yellow]")
        return

    console.print(f"[green]✓ Selected {len(business_types)} business type(s)[/green]")

    # Step 2: Select cities
    cities = select_cities()
    if not cities:
        console.print("[yellow]No cities selected. Exiting.[/yellow]")
        return

    console.print(f"[green]✓ Selected {len(cities)} location(s)[/green]")

    # Step 3: Configure options
    options = configure_search_options()

    # Confirm and run
    if confirm_search(business_types, cities, options):
        run_scrape(db, business_types, cities, options)
    else:
        console.print("[yellow]Search cancelled.[/yellow]")


def quick_search(db: Database):
    """Quick search with minimal prompts."""
    print_header()

    console.print("[bold blue]Quick Search[/bold blue]\n")

    # Quick business type selection
    bt_choices = [
        Choice(title=f"{bt.icon} {bt.name}", value=bt)
        for bt in list(BUSINESS_TYPES.values())[:10]  # Top 10
    ]
    bt_choices.append(Choice(title="✏️  Custom...", value="custom"))

    bt_selected = questionary.select("Select business type:", choices=bt_choices).ask()

    if bt_selected == "custom":
        query = questionary.text("Enter search query:").ask()
        if not query:
            return
        business_type = BusinessType(
            key="custom", name=query, icon="🔍", queries=[query], description=""
        )
    else:
        business_type = bt_selected

    # Quick city selection
    city_choices = [Choice(title=c.name, value=c) for c in list(CITIES.values())[:10]]
    city_choices.append(Choice(title="✏️  Custom...", value="custom"))

    city_selected = questionary.select("Select city:", choices=city_choices).ask()

    if city_selected == "custom":
        location = questionary.text("Enter location:").ask()
        if not location:
            return
        city = City(key="custom", name=location, region="Custom", queries=[location])
    else:
        city = city_selected

    # Run search
    config = SearchConfig(
        query=business_type.queries[0], location=city.queries[0], max_results=20, headless=True
    )

    console.print(
        f"\n[bold green]Searching for {business_type.name} in {city.name}...[/bold green]\n"
    )

    scraper = GoogleMapsScraper(config)
    result = scraper.scrape()

    if result.businesses:
        db.save_search_result(result)
        db.save_businesses(result.businesses)
        display_businesses(result.businesses)
        console.print(f"\n[green]✓ Saved {len(result.businesses)} businesses[/green]")
    else:
        console.print("[yellow]No businesses found[/yellow]")


def display_businesses(businesses: List[Business]):
    """Display businesses in a wide table with all details."""
    table = Table(title=f"Found {len(businesses)} Businesses", box=box.ROUNDED, expand=True)

    table.add_column("ID", style="dim", width=5)
    table.add_column("Name", style="cyan", min_width=25, max_width=35)
    table.add_column("Category", style="magenta", min_width=12, max_width=18)
    table.add_column("Rating", justify="center", width=7)
    table.add_column("Phone", style="green", min_width=12, max_width=16)
    table.add_column("Address", style="blue", min_width=25, max_width=40)
    table.add_column("Website", style="cyan", min_width=15, max_width=25)
    table.add_column("Maps", style="magenta", width=12)
    table.add_column("Status", style="yellow", width=12)

    for biz in businesses:
        rating = f"⭐{biz.rating}" if biz.rating else "-"
        phone = (biz.phone[:13] + "..") if biz.phone and len(biz.phone) > 13 else (biz.phone or "-")
        status = biz.contact_status or "not_contacted"

        # Format address - remove leading emoji/trash if present
        address = biz.address or "-"
        address = re.sub(r"^[\s\ue0c0\ue0c1]+", "", address)  # Remove leading spaces and map emojis
        address = address[:38] + ".." if len(address) > 40 else address

        # Format website - extract domain only
        website = "-"
        if biz.website:
            try:
                domain = urlparse(biz.website).netloc
                website = domain[:23] + ".." if len(domain) > 25 else domain
            except Exception:
                website = biz.website[:23] + ".." if len(biz.website) > 25 else biz.website

        # Format maps URL - make it a clickable link
        maps_display = "-"
        if biz.google_maps_url:
            maps_display = f"[link={biz.google_maps_url}]Open Maps[/link]"

        table.add_row(
            str(biz.id or "-"),
            biz.name[:33] + ".." if len(biz.name) > 35 else biz.name,
            (biz.category or "-")[:16],
            rating,
            phone,
            address,
            website,
            maps_display,
            status[:11],
        )

    console.print(table)


def list_businesses(db: Database):
    """List and filter businesses."""
    print_header()

    console.print("[bold blue]List Businesses[/bold blue]\n")

    # Filter options
    filter_choice = questionary.select(
        "Filter by:",
        choices=[
            Choice(title="📋 All businesses", value="all"),
            Choice(title="⭐ By contact status", value="status"),
            Choice(title="🏷️  By category", value="category"),
            Choice(title="📍 By location", value="location"),
            Choice(title="🔍 Search by name", value="search"),
        ],
    ).ask()

    kwargs = {"limit": 50}

    if filter_choice == "status":
        status = questionary.select(
            "Select status:",
            choices=[
                Choice(title="🔘 Not Contacted", value="not_contacted"),
                Choice(title="📞 Contacted", value="contacted"),
                Choice(title="✅ Interested", value="interested"),
                Choice(title="❌ Not Interested", value="not_interested"),
                Choice(title="📅 Callback", value="callback"),
            ],
        ).ask()
        kwargs["contact_status"] = status
    elif filter_choice == "category":
        category = questionary.text("Enter category:").ask()
        kwargs["category"] = category
    elif filter_choice == "location":
        location = questionary.text("Enter location:").ask()
        kwargs["location"] = location
    elif filter_choice == "search":
        query = questionary.text("Search name/address:").ask()
        kwargs["query"] = query

    businesses = db.search_businesses(**kwargs)

    if businesses:
        display_businesses(businesses)
    else:
        console.print("[yellow]No businesses found[/yellow]")


def update_business(db: Database):
    """Update a business contact status."""
    print_header()

    console.print("[bold blue]Update Business[/bold blue]\n")

    # Show recent businesses
    businesses = db.search_businesses(limit=20)

    if not businesses:
        console.print("[yellow]No businesses found[/yellow]")
        return

    choices = [Choice(title=f"{b.name} ({b.contact_status})", value=b) for b in businesses]

    business = questionary.select("Select business to update:", choices=choices).ask()

    if not business:
        return

    if business.id is None:
        console.print("[red]Cannot update selected business: missing database ID[/red]")
        return

    # Select new status
    status = questionary.select(
        "Update status to:",
        choices=[
            Choice(title="🔘 Not Contacted", value="not_contacted"),
            Choice(title="📞 Contacted", value="contacted"),
            Choice(title="✅ Interested", value="interested"),
            Choice(title="❌ Not Interested", value="not_interested"),
            Choice(title="📅 Callback", value="callback"),
        ],
    ).ask()

    notes = questionary.text("Add notes (optional):").ask()

    success = db.update_contact_status(business.id, status, notes or None)

    if success:
        console.print(f"[green]✓ Updated {business.name} to {status}[/green]")
    else:
        console.print("[red]Failed to update[/red]")


def show_stats(db: Database):
    """Show database statistics."""
    print_header()

    stats = db.get_statistics()

    console.print(
        Panel(
            f"[bold]Database Statistics[/bold]\n\n"
            f"Total Businesses: [cyan]{stats.get('total_businesses', 0)}[/cyan]\n"
            f"Total Searches: [cyan]{stats.get('total_searches', 0)}[/cyan]\n"
            f"Average Rating: [cyan]{stats.get('average_rating', 0):.2f}[/cyan]",
            title="📊 Stats",
            border_style="green",
        )
    )

    if stats.get("by_contact_status"):
        table = Table(title="Contact Status", box=box.ROUNDED)
        table.add_column("Status", style="cyan")
        table.add_column("Count", justify="right", style="green")

        for status, count in stats["by_contact_status"].items():
            table.add_row(status, str(count))

        console.print(table)

    if stats.get("top_categories"):
        table = Table(title="Top Categories", box=box.ROUNDED)
        table.add_column("Category", style="cyan")
        table.add_column("Count", justify="right", style="green")

        for category, count in list(stats["top_categories"].items())[:5]:
            table.add_row(category, str(count))

        console.print(table)


def export_data(db: Database):
    """Export data to JSON."""
    print_header()

    console.print("[bold blue]Export Data[/bold blue]\n")

    filename = questionary.text("Enter filename:", default="businesses.json").ask()

    if not filename:
        return

    # Optional filter
    use_filter = questionary.confirm("Apply filter?", default=False).ask()

    filters = None
    if use_filter:
        status = questionary.select(
            "Filter by status:",
            choices=[
                Choice(title="All", value=None),
                Choice(title="Not Contacted", value="not_contacted"),
                Choice(title="Interested", value="interested"),
            ],
        ).ask()

        if status:
            filters = {"contact_status": status}

    count = db.export_to_json(filename, filters)
    console.print(f"[green]✓ Exported {count} businesses to {filename}[/green]")


def delete_business_menu(db: Database):
    """Show delete submenu."""
    print_header()
    console.print("[bold red]Delete Business[/bold red]\n")

    choice = questionary.select(
        "What would you like to delete?",
        choices=[
            Choice(title="🗑️  Delete Single Business", value="single"),
            Choice(title="💣 Delete All Businesses", value="all"),
            Separator(),
            Choice(title="⬅️  Back to Main Menu", value="back"),
        ],
    ).ask()

    if choice == "single":
        delete_single_business(db)
    elif choice == "all":
        delete_all_businesses_cli(db)


def delete_single_business(db: Database):
    """Delete a single business."""
    print_header()
    console.print("[bold red]Delete Single Business[/bold red]\n")

    # Show recent businesses
    businesses = db.search_businesses(limit=20)

    if not businesses:
        console.print("[yellow]No businesses found[/yellow]")
        return

    choices = [Choice(title=f"{b.name} ({b.address or 'No address'})", value=b) for b in businesses]

    business = questionary.select("Select business to delete:", choices=choices).ask()

    if business:
        # Confirmation
        confirm = questionary.confirm(
            f"Are you sure you want to delete '{business.name}'?", default=False
        ).ask()

        if confirm:
            success = db.delete_business(business.id)
            if success:
                console.print(f"[green]✓ Deleted '{business.name}'[/green]")
            else:
                console.print(f"[red]✗ Failed to delete '{business.name}'[/red]")


def delete_all_businesses_cli(db: Database):
    """Delete all businesses."""
    print_header()
    console.print("[bold red]Delete All Businesses[/bold red]\n")

    # Get count
    stats = db.get_statistics()
    count = stats.get("total_businesses", 0)

    if count == 0:
        console.print("[yellow]No businesses to delete[/yellow]")
        return

    console.print(f"[red]⚠️  This will delete ALL {count} businesses permanently![/red]\n")

    # Confirmation
    confirm = questionary.confirm(
        f"Are you sure you want to delete all {count} businesses?", default=False
    ).ask()

    if confirm:
        deleted_count = db.delete_all_businesses()
        console.print(f"[green]✓ Deleted {deleted_count} businesses[/green]")


def main_menu(db: Database):
    """Show main menu and handle selection."""
    while True:
        print_header()

        choice = questionary.select(
            "What would you like to do?",
            choices=[
                Choice(title="🔍 Interactive Search (Multi-select)", value="interactive"),
                Choice(title="⚡ Quick Search", value="quick"),
                Separator(),
                Choice(title="📋 List Businesses", value="list"),
                Choice(title="🗑️  Delete Business", value="delete"),
                Choice(title="✏️  Update Business", value="update"),
                Choice(title="📊 Statistics", value="stats"),
                Choice(title="📤 Export Data", value="export"),
                Separator(),
                Choice(title="❌ Exit", value="exit"),
            ],
            instruction="Use arrow keys to navigate, Enter to select",
        ).ask()

        if choice == "interactive":
            interactive_search(db)
        elif choice == "quick":
            quick_search(db)
        elif choice == "list":
            list_businesses(db)
        elif choice == "delete":
            delete_business_menu(db)
        elif choice == "update":
            update_business(db)
        elif choice == "stats":
            show_stats(db)
        elif choice == "export":
            export_data(db)
        elif choice == "exit":
            console.print("\n[dim]Goodbye! 👋[/dim]\n")
            break

        # Pause before returning to menu
        if choice != "exit":
            console.print()
            questionary.press_any_key_to_continue("Press any key to continue...").ask()


@click.command()
@click.option(
    "--db-path", default=DEFAULT_DB_PATH, help="Path to SQLite database file", type=click.Path()
)
@click.option(
    "--command",
    type=click.Choice(["interactive", "quick", "list", "delete", "update", "stats", "export"]),
    help="Run a specific command directly",
)
def main(db_path: str, command: Optional[str]):
    """
    🗺️  Google Maps Business Scraper CLI

    Interactive tool for scraping business listings from Google Maps.
    Perfect for door-to-door marketing lead generation.

    Run without arguments for the interactive menu.
    """
    db = Database(db_path)

    if command:
        if command == "interactive":
            interactive_search(db)
        elif command == "quick":
            quick_search(db)
        elif command == "list":
            list_businesses(db)
        elif command == "delete":
            delete_business_menu(db)
        elif command == "update":
            update_business(db)
        elif command == "stats":
            show_stats(db)
        elif command == "export":
            export_data(db)
    else:
        main_menu(db)


if __name__ == "__main__":
    main()
