from textual.app import ComposeResult, on
from textual.containers import Container, Vertical, Horizontal, ScrollableContainer
from textual.widgets import Header, Footer, Static, Button, Input, Label, Select
from textual.binding import Binding
from textual import work
from textual.widgets.select import Option
import os
import io
import sys
from contextlib import redirect_stdout, redirect_stdin
from main import search_and_select, download_audio, download_video, show_formats

class YouTubeDownloaderTUI(Static):
    """Textual UI wrapper for YouTube downloader"""

    def __init__(self):
        super().__init__()
        self.current_url = None
        self.search_results = []

    def compose(self) -> ComposeResult:
        yield Vertical(
            Label("🎬 YouTube Media Downloader", id="title"),
            Label("Enter URL or search term:", id="subtitle"),
            
            # Input section
            Input(
                id="user_input",
                placeholder="YouTube URL or search query...",
            ),
            Button("🔍 Search / Set URL", id="search_btn", variant="primary"),
            
            # Status section
            Label("", id="status_label"),
            
            # Results section (for search results)
            ScrollableContainer(
                Label("", id="results_display"),
                id="results_container"
            ),
            
            # Download options
            Horizontal(
                Button("🎵 Audio Only", id="audio_btn", variant="success"),
                Button("🎬 Video", id="video_btn", variant="success"),
                id="download_buttons"
            ),
            
            # Control buttons
            Horizontal(
                Button("Clear", id="clear_btn"),
                Button("Exit", id="exit_btn", variant="error"),
            ),
            
            id="main_container"
        )

    def on_mount(self):
        self.query_one("#user_input").focus()
        self.update_status("Ready! Enter a URL or search term.")

    def update_status(self, message: str, severity: str = "info"):
        """Update status label"""
        label = self.query_one("#status_label", Label)
        label.update(f"[{severity.upper()}] {message}")
        
        if severity == "error":
            self.notify(message, severity="error")
        elif severity == "info":
            self.notify(message, timeout=3)

    @on(Button.Pressed, "#search_btn")
    def handle_search(self):
        user_input = self.query_one("#user_input", Input).value.strip()
        
        if not user_input:
            self.update_status("Please enter a URL or search term", "error")
            return
        
        # Check if it's a URL
        if user_input.startswith(("http://", "https://", "www.")):
            self.current_url = user_input
            self.update_status(f"✅ URL set: {user_input[:50]}...", "success")
            self.show_download_buttons()
        else:
            # It's a search query
            self.update_status("🔍 Searching YouTube...", "info")
            self.perform_search(user_input)

    @work(exclusive=True)
    async def perform_search(self, query: str):
        """Async search with output capture"""
        try:
            # Capture print output from search_and_select
            captured_output = io.StringIO()
            
            # Temporarily redirect stdout
            old_stdout = sys.stdout
            sys.stdout = captured_output
            
            # This will show the search results and wait for user input (via input())
            # We need to handle this differently
            url = await self.async_search_and_select(query)
            
            sys.stdout = old_stdout
            
            if url:
                self.current_url = url
                self.update_status(f"✅ Selected: {url[:50]}...", "success")
                self.show_download_buttons()
            else:
                self.update_status("❌ Search cancelled or no results", "error")
                
        except Exception as e:
            sys.stdout = old_stdout
            self.update_status(f"❌ Search failed: {str(e)}", "error")

    async def async_search_and_select(self, query: str):
        """
        Async wrapper for search_and_select.
        Since search_and_select uses input(), we'll extract the data
        and show it in a Textual dialog instead.
        """
        import yt_dlp
        
        try:
            # Replicate search logic without print/input
            ydl_opts = {
                'extract_flat': True,
                'quiet': True,
                'no_warnings': True,
            }
            
            search_query = f"ytsearch5:{query}"
            
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(search_query, download=False)
                entries = info.get('entries', [])
            
            if not entries:
                return None
            
            # Display results in Textual UI instead of terminal
            self.display_search_results(entries)
            
            # For now, return the first result (you can improve this with a select dialog)
            # Or return None to let the user choose
            return None
            
        except Exception as e:
            return None

    def display_search_results(self, entries):
        """Display search results in the UI"""
        results_text = "Search Results:\n"
        for i, entry in enumerate(entries):
            title = entry.get('title', 'Unknown')
            uploader = entry.get('uploader', 'Unknown')
            duration = entry.get('duration', 0)
            
            if duration:
                mins, secs = divmod(int(duration), 60)
                dur_str = f"{mins}:{secs:02d}"
            else:
                dur_str = "Live"
            
            results_text += f"\n[{i+1}] {title}\n    {uploader} | {dur_str}"
        
        results_label = self.query_one("#results_display", Label)
        results_label.update(results_text)

    def show_download_buttons(self):
        """Show download option buttons"""
        buttons = self.query_one("#download_buttons", Horizontal)
        buttons.display = True

    @on(Button.Pressed, "#audio_btn")
    def handle_audio_download(self):
        if not self.current_url:
            self.update_status("No URL selected", "error")
            return
        
        self.update_status("⬇️ Downloading audio...", "info")
        self.start_download(self.current_url, is_audio=True)

    @on(Button.Pressed, "#video_btn")
    def handle_video_download(self):
        if not self.current_url:
            self.update_status("No URL selected", "error")
            return
        
        self.update_status("⬇️ Downloading video...", "info")
        self.start_download(self.current_url, is_audio=False)

    @work(exclusive=True)
    async def start_download(self, url: str, is_audio: bool):
        """Async download wrapper"""
        try:
            # Capture output from download functions
            captured_output = io.StringIO()
            old_stdout = sys.stdout
            sys.stdout = captured_output
            
            if is_audio:
                download_audio(url, 'downloads')
            else:
                download_video(url, 'downloads')
            
            sys.stdout = old_stdout
            output = captured_output.getvalue()
            
            self.update_status("✅ Download complete!", "success")
            self.notify("Check your 'downloads' folder!", severity="information")
            
        except Exception as e:
            sys.stdout = old_stdout
            self.update_status(f"❌ Download failed: {str(e)}", "error")

    @on(Button.Pressed, "#clear_btn")
    def handle_clear(self):
        self.query_one("#user_input", Input).value = ""
        self.query_one("#results_display", Label).update("")
        self.query_one("#status_label", Label).update("")
        self.current_url = None
        self.query_one("#download_buttons", Horizontal).display = False
        self.update_status("Cleared")

    @on(Button.Pressed, "#exit_btn")
    def handle_exit(self):
        self.app.exit()


class DownloaderApp:
    """Main Textual Application"""
    
    @staticmethod
    def create_app():
        from textual.app import App
        
        class App_(App):
            CSS = """
            Screen {
                background: $surface;
            }
            
            #title {
                dock: top;
                height: 1;
                content-align: center middle;
                background: $accent;
                color: $text;
                text-style: bold;
                border-bottom: solid $primary;
            }
            
            #main_container {
                width: 100%;
                padding: 1;
            }
            
            Input {
                margin: 1 0;
            }
            
            Button {
                margin: 0 1;
            }
            
            #results_container {
                height: auto;
                max-height: 10;
                border: solid $primary;
                margin: 1 0;
                background: $panel;
            }
            
            #download_buttons {
                margin: 1 0;
                display: none;
            }
            
            #status_label {
                margin: 1 0;
                color: $text-muted;
            }
            """
            
            def compose(self) -> ComposeResult:
                yield Header()
                yield YouTubeDownloaderTUI()
                yield Footer()
        
        return App_()


# Run the app
if __name__ == "__main__":
    app = DownloaderApp.create_app()
    app.run()
