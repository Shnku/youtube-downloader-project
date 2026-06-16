import sys

def main():
    if len(sys.argv) > 1 and sys.argv[1] == '--cli':
        # Use old CLI (original main.py)
        print("=== YouTube Media Downloader (CLI Mode) ===")
        from main import search_and_select, download_audio, download_video
        
        user_input = input("Enter a YouTube URL OR a Search Term:\n").strip()
        
        if not user_input:
            print("Invalid input")
            exit()
        
        if user_input.startswith(("http://", "https://", "www.")):
            url = user_input
        else:
            url = search_and_select(user_input)
        
        if not url:
            exit()
        
        choice = input(
            f"\nTarget URL: {url}\n"
            "Download audio only?\n"
            "Press Y for Yes\n"
            "Press N for No\n"
        ).strip().lower()
        
        if choice == 'y':
            download_audio(url)
        elif choice == 'n':
            download_video(url)
        else:
            print("Invalid choice")
    else:
        # Use Textual TUI (default and recommended)
        from textual_ui import DownloaderApp
        app = DownloaderApp.create_app()
        app.run()

if __name__ == "__main__":
    main()
