"""
Textual TUI for browsing Google Maps business data.

Usage:
    gmaps  # Select "Browse Businesses" from menu
    gmaps --command browse  # Direct TUI access
"""

import webbrowser
from typing import List, Optional
from urllib.parse import urlparse

from textual.app import App, ComposeResult
from textual.containers import Horizontal, Container
from textual.screen import ModalScreen
from textual.widgets import (
    DataTable,
    Input,
    Label,
    Button,
    Footer,
    Header,
)
from textual.reactive import reactive
from textual.binding import Binding

from .database import Database
from .models import Business


class HelpScreen(ModalScreen[None]):
    """Modal screen showing keyboard shortcuts help."""

    CSS = """
    HelpScreen {
        align: center middle;
    }

    #help-container {
        width: 60;
        height: auto;
        border: thick $background 80%;
        background: $surface;
        padding: 1 2;
    }

    #help-title {
        text-align: center;
        text-style: bold;
        color: $accent;
        margin-bottom: 1;
    }

    .help-row {
        height: auto;
        margin: 0 0 1 0;
    }

    .help-key {
        width: 12;
        color: $text-accent;
        text-style: bold;
    }

    .help-desc {
        width: 1fr;
    }

    #close-btn {
        margin-top: 1;
        width: 100%;
    }
    """

    def compose(self) -> ComposeResult:
        with Container(id="help-container"):
            yield Label("⌨️ Keyboard Shortcuts", id="help-title")

            shortcuts = [
                ("↑ / ↓", "Navigate up/down"),
                ("Enter", "View business details"),
                ("o", "Open Google Maps in browser"),
                ("/", "Search/filter businesses"),
                ("d", "Delete selected business"),
                ("r", "Refresh data"),
                ("q", "Quit application"),
                ("?", "Show this help"),
            ]

            for key, desc in shortcuts:
                with Horizontal(classes="help-row"):
                    yield Label(key, classes="help-key")
                    yield Label(desc, classes="help-desc")

            yield Button("Close [Enter/Esc]", id="close-btn", variant="primary")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        self.dismiss()

    def on_key(self, event) -> None:
        if event.key in ("enter", "escape", "?"):
            self.dismiss()


class DetailScreen(ModalScreen[None]):
    """Modal screen for viewing business details."""

    CSS = """
    DetailScreen {
        align: center middle;
    }

    #detail-container {
        width: 80;
        height: auto;
        max-height: 80%;
        border: thick $background 80%;
        background: $surface;
        padding: 1 2;
    }

    #detail-title {
        text-align: center;
        text-style: bold;
        color: $accent;
        margin-bottom: 1;
    }

    .detail-row {
        height: auto;
        margin: 0 0 1 0;
    }

    .detail-label {
        width: 12;
        color: $text-muted;
    }

    .detail-value {
        width: 1fr;
    }

    #close-btn {
        margin-top: 1;
        width: 100%;
    }
    """

    def __init__(self, business: Business) -> None:
        super().__init__()
        self.business = business

    def compose(self) -> ComposeResult:
        with Container(id="detail-container"):
            yield Label(self.business.name, id="detail-title")

            details = [
                ("ID", str(self.business.id or "-")),
                ("Category", self.business.category or "-"),
                ("Rating", f"⭐ {self.business.rating}" if self.business.rating else "-"),
                ("Reviews", str(self.business.review_count) if self.business.review_count else "-"),
                ("Phone", self.business.phone or "-"),
                ("Address", self.business.address or "-"),
                ("Website", self.business.website or "-"),
                ("Email", self.business.email or "-"),
                ("Status", self.business.contact_status),
                ("Notes", self.business.notes or "-"),
            ]

            for label, value in details:
                with Horizontal(classes="detail-row"):
                    yield Label(f"{label}:", classes="detail-label")
                    yield Label(value, classes="detail-value")

            yield Button("Close [Enter/Esc]", id="close-btn", variant="primary")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        self.dismiss()

    def on_key(self, event) -> None:
        if event.key in ("enter", "escape"):
            self.dismiss()


class ConfirmDeleteScreen(ModalScreen[bool]):
    """Modal screen for confirming deletion."""

    CSS = """
    ConfirmDeleteScreen {
        align: center middle;
    }

    #confirm-container {
        width: 50;
        height: auto;
        border: thick $error 60%;
        background: $surface;
        padding: 1 2;
    }

    #confirm-title {
        text-align: center;
        text-style: bold;
        color: $error;
        margin-bottom: 1;
    }

    #confirm-message {
        text-align: center;
        margin-bottom: 1;
    }

    #button-row {
        height: auto;
        align: center middle;
    }

    #button-row Button {
        margin: 0 1;
    }
    """

    def __init__(self, business_name: str) -> None:
        super().__init__()
        self.business_name = business_name

    def compose(self) -> ComposeResult:
        with Container(id="confirm-container"):
            yield Label("⚠️ Confirm Delete", id="confirm-title")
            name_display = (
                f"Delete '{self.business_name[:30]}...'?"
                if len(self.business_name) > 30
                else f"Delete '{self.business_name}'?"
            )
            yield Label(name_display, id="confirm-message")
            with Horizontal(id="button-row"):
                yield Button("Cancel [Esc]", id="cancel", variant="default")
                yield Button("Delete [d]", id="confirm", variant="error")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        self.dismiss(event.button.id == "confirm")

    def on_key(self, event) -> None:
        if event.key == "d":
            self.dismiss(True)
        elif event.key == "escape":
            self.dismiss(False)


class BusinessBrowserScreen(ModalScreen[None]):
    """Main TUI screen for browsing business data."""

    CSS = """
    BusinessBrowserScreen {
        layout: vertical;
    }

    #search-bar {
        height: auto;
        display: none;
        padding: 0 1;
    }

    #search-bar.active {
        display: block;
    }

    #search-input {
        width: 100%;
    }

    #table-container {
        height: 1fr;
        overflow: auto;
    }

    DataTable {
        width: 100%;
        height: 100%;
    }

    #status-bar {
        height: auto;
        padding: 0 1;
        background: $surface;
        color: $text-muted;
    }

    #no-results {
        display: none;
        height: 100%;
        content-align: center middle;
        color: $text-muted;
    }

    #no-results.active {
        display: block;
    }
    """

    BINDINGS = [
        Binding("?", "help", "Help", show=True),
        Binding("/", "search", "Search", show=True),
        Binding("enter", "view", "View", show=True),
        Binding("o", "open_maps", "Open Maps", show=True),
        Binding("d", "delete", "Delete", show=True),
        Binding("r", "refresh", "Refresh", show=True),
        Binding("escape", "clear_search", "Clear Search", show=False),
    ]

    search_query: reactive[str] = reactive("")
    businesses: reactive[List[Business]] = reactive([])

    def __init__(self, db: Database) -> None:
        super().__init__()
        self.db = db
        self._all_businesses: List[Business] = []

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)

        with Horizontal(id="search-bar"):
            yield Input(
                placeholder="Type to filter... (Enter to confirm, Esc to close)", id="search-input"
            )

        with Container(id="table-container"):
            yield DataTable(id="business-table")
            yield Label("No businesses found", id="no-results")

        yield Label("Loading...", id="status-bar")
        yield Footer()

    def on_mount(self) -> None:
        table = self.query_one("#business-table", DataTable)

        table.add_columns(
            "#",
            "Name",
            "Category",
            "Rating",
            "Phone",
            "Address",
            "Maps",
        )

        self.load_businesses()
        table.focus()

    def load_businesses(self) -> None:
        self._all_businesses = self.db.get_all_businesses()
        self.apply_filter()

    def apply_filter(self) -> None:
        if self.search_query:
            query_lower = self.search_query.lower()
            self.businesses = [
                b
                for b in self._all_businesses
                if (
                    query_lower in b.name.lower()
                    or query_lower in (b.address or "").lower()
                    or query_lower in (b.category or "").lower()
                    or query_lower in (b.phone or "").lower()
                )
            ]
        else:
            self.businesses = self._all_businesses

        self.update_status()

    def watch_businesses(self, businesses: List[Business]) -> None:
        self.update_table()

    def update_table(self) -> None:
        table = self.query_one("#business-table", DataTable)
        table.clear()

        no_results = self.query_one("#no-results", Label)
        if not self.businesses:
            no_results.add_class("active")
            table.display = False
        else:
            no_results.remove_class("active")
            table.display = True

            for idx, biz in enumerate(self.businesses, start=1):
                address_display = (
                    biz.address[:35] + "..."
                    if biz.address and len(biz.address) > 35
                    else (biz.address or "-")
                )
                maps_display = "[Open]" if biz.google_maps_url else "-"
                table.add_row(
                    str(idx),
                    biz.name,
                    biz.category or "-",
                    f"⭐ {biz.rating}" if biz.rating else "-",
                    biz.phone or "-",
                    address_display,
                    maps_display,
                    key=str(biz.id) if biz.id else None,
                )

    def update_status(self) -> None:
        status = self.query_one("#status-bar", Label)
        total = len(self._all_businesses)
        showing = len(self.businesses)

        if self.search_query:
            status.update(f"Showing {showing}/{total} | Filter: '{self.search_query}'")
        else:
            status.update(f"Showing {showing} businesses | Press '/' to search, '?' for help")

    def action_search(self) -> None:
        search_bar = self.query_one("#search-bar", Horizontal)
        search_bar.add_class("active")
        self.query_one("#search-input", Input).focus()

    def action_clear_search(self) -> None:
        self.search_query = ""
        search_bar = self.query_one("#search-bar", Horizontal)
        search_bar.remove_class("active")
        self.query_one("#search-input", Input).value = ""
        self.apply_filter()
        self.query_one("#business-table", DataTable).focus()

    def action_refresh(self) -> None:
        self.load_businesses()
        self.notify("Data refreshed", title="Success", severity="information")

    def action_help(self) -> None:
        self.app.push_screen(HelpScreen())

    def action_view(self) -> None:
        table = self.query_one("#business-table", DataTable)
        cursor_row = table.cursor_row

        if cursor_row is not None and 0 <= cursor_row < len(self.businesses):
            business = self.businesses[cursor_row]
            self.app.push_screen(DetailScreen(business))

    def action_open_maps(self) -> None:
        """Open Google Maps URL in browser."""
        table = self.query_one("#business-table", DataTable)
        cursor_row = table.cursor_row

        if cursor_row is None or not (0 <= cursor_row < len(self.businesses)):
            self.notify("No business selected", severity="warning")
            return

        business = self.businesses[cursor_row]

        if not business.google_maps_url:
            self.notify("No Google Maps URL available for this business", severity="error")
            return

        # Validate URL is a legitimate Google Maps URL
        url = business.google_maps_url
        try:
            parsed = urlparse(url)
            if parsed.scheme not in ("http", "https"):
                self.notify("Invalid URL protocol", severity="error")
                return
            if not parsed.netloc or not any(
                domain in parsed.netloc.lower() for domain in ["google.com", "maps.google"]
            ):
                self.notify("Invalid Google Maps URL", severity="error")
                return
        except Exception:
            self.notify("Invalid URL format", severity="error")
            return

        webbrowser.open(url)
        self.notify(f"Opening Google Maps for {business.name}", severity="information")

    def action_delete(self) -> None:
        table = self.query_one("#business-table", DataTable)
        cursor_row = table.cursor_row

        if cursor_row is None or not (0 <= cursor_row < len(self.businesses)):
            self.notify("No business selected", severity="warning")
            return

        business = self.businesses[cursor_row]

        if not business.id:
            self.notify("Cannot delete: invalid business ID", severity="error")
            return

        # Capture ID and name by value to avoid closure reference issues
        business_id = business.id
        business_name = business.name

        def on_confirm(confirmed: bool) -> None:
            if confirmed:
                success = self.db.delete_business(business_id)
                if success:
                    # Find and remove from list by ID
                    for idx, b in enumerate(self._all_businesses):
                        if b.id == business_id:
                            self._all_businesses.pop(idx)
                            break
                    self.apply_filter()
                    self.notify(f"Deleted '{business_name}'", severity="information")
                else:
                    self.notify("Failed to delete", severity="error")

        self.app.push_screen(ConfirmDeleteScreen(business_name), on_confirm)

    def on_input_changed(self, event: Input.Changed) -> None:
        if event.input.id == "search-input":
            self.search_query = event.value
            self.apply_filter()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id == "search-input":
            self.query_one("#business-table", DataTable).focus()

    def on_key(self, event) -> None:
        # Handle help
        if event.key == "?":
            search_bar = self.query_one("#search-bar", Horizontal)
            if "active" not in search_bar.classes:
                self.action_help()
                event.stop()
                return

        if event.key == "escape":
            search_bar = self.query_one("#search-bar", Horizontal)
            if "active" in search_bar.classes:
                self.action_clear_search()
                event.stop()
                return

        if event.key == "slash":
            search_bar = self.query_one("#search-bar", Horizontal)
            if "active" not in search_bar.classes:
                self.action_search()
                event.stop()


class BusinessTUI(App[None]):
    """Textual TUI for Google Maps business data."""

    CSS = """
    Screen {
        align: center middle;
    }
    """

    BINDINGS = [
        Binding("q", "quit", "Quit", show=True, priority=True),
    ]

    def __init__(self, db: Optional[Database] = None) -> None:
        super().__init__()
        self.db = db or Database()

    def on_mount(self) -> None:
        self.push_screen(BusinessBrowserScreen(self.db))


def run_tui(db: Optional[Database] = None) -> None:
    """Run the TUI application."""
    app = BusinessTUI(db)
    app.run()
