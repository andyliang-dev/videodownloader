# Media Downloader Suite

A cross-platform desktop media extraction and conversion engine built with Python, [`yt-dlp`](https://github.com/yt-dlp/yt-dlp), and [`FFmpeg`](https://ffmpeg.org/). Designed for fast, friction-free downloads from YouTube and any platform supported by `yt-dlp`.

> **Zero-Setup Standalone Executable:** Packaged into a single standalone Windows `.exe` with `yt-dlp`, `FFmpeg`, and all runtime dependencies bundled inside—no Python installation or manual `PATH` configuration required.

![App Screenshot](assets/metadata.png)

## Features

- **Broad Platform Support:** Paste a link from YouTube or any other site supported by `yt-dlp` to extract and download media.
- **Two-Step Extraction Workflow:**
  1. **Metadata Preview:** Fetches and displays the video title, thumbnail preview, duration, and full description before downloading.
  2. **Format & Container Selection:** Choose between Video, Audio, or Thumbnail modes with customizable output formats.
- **Flexible Format Options:**
  - **Video:** Automatically captures source resolution and source framerate in **MP4** or **MKV**.
  - **Audio:** Extracts and converts audio to **MP3**, **M4A**, **FLAC**, **WAV**, or **Opus**.
  - **Thumbnail:** Saves cover thumbnails in **JPG**, **PNG**, or **WebP**.
- **Real-Time Progress & Safe Cancellation:** Live bottom status bar showing download percentage and transfer speed, with instant cancellation that cleanly wipes incomplete/partial files from disk.
- **Smart Storage & File Management:**
  - Displays live available disk space for the selected output directory.
  - Remembers your last chosen download directory across sessions (`folder_memory.py`).
  - Automatically resolves filename collisions by appending incremental counters (`(1)`, `(2)`, etc.) without overwriting existing files.
- **Bilingual UI (English & Simplified Chinese):** Instant language switching (`English` / `中文`) from the top-right toggle (`locales.py`), with automatic persistence across restarts.

## Project Structure

```text
videodownloader/
├── main.py             # Application entry point
├── logic/              # Asynchronous extraction, download workers & file handling
├── ui/                 # Desktop GUI components and layout
├── locales.py          # English & Simplified Chinese localization strings
└── folder_memory.py    # Persistent storage for user preferences & last directory
```

## Getting Started

### Option 1: Standalone Windows Executable (Recommended)
1. Download the latest standalone `.exe` from the [Releases](https://github.com/andyliang-dev/videodownloader/releases) page.
2. Double-click the executable to launch—all dependencies (`yt-dlp`, `FFmpeg`, Python runtime) are already bundled inside.

### Option 2: Run from Source
1. **Clone the repository:**
   ```bash
   git clone [https://github.com/andyliang-dev/videodownloader.git](https://github.com/andyliang-dev/videodownloader.git)
   cd videodownloader
   ```

2. **Install dependencies:**
   ```bash
   pip install yt-dlp
   ```
   *(Ensure `FFmpeg` is installed on your system `PATH` if running directly from source.)*

3. **Run the application:**
   ```bash
   python main.py
   ```

## Usage

1. Paste a media URL into the input field (or click **Paste**) and click **Start Extraction**.
2. Review the retrieved title, duration, thumbnail, and description in the preview panel.
3. Select **Video**, **Audio**, or **Thumbnail** and pick your desired output format (`mp4`, `mkv`, `mp3`, `flac`, etc.).
4. Confirm your destination folder (check available free space on the right) and click **Download**.

## License

MIT License — Developed by [Andy Liang](https://github.com/andyliang-dev).
