import os
import threading
import subprocess
import sys
import yt_dlp
import imageio_ffmpeg
from PIL import Image
import glob
import urllib.request
import io
import re

class DownloadWorker:
    def __init__(self):
        self.is_running = False
        self.progress = 0.0
        self.status_message = "Ready for deployment."
        self.metadata = None
        self._thread = None
        self.cancel_requested = False

    def get_state(self):
        return {
            "is_running": self.is_running,
            "progress": self.progress,
            "status_message": self.status_message,
            "metadata": self.metadata
        }

    def cancel_download(self):
        if not self.is_running:
            return
        self.cancel_requested = True
        self.status_message = "Cancelling download..."

    def cleanup_partial_files(self, candidate_path, outtmpl_base):
        try:
            if candidate_path and os.path.exists(candidate_path):
                os.remove(candidate_path)
            if outtmpl_base:
                pattern = f"{outtmpl_base}*"
                for fpath in glob.glob(pattern):
                    if os.path.exists(fpath):
                        os.remove(fpath)
        except Exception as e:
            print(f"Error cleaning up partial files: {e}")

    def fetch_metadata(self, url):
        if self.is_running:
            return
        self.is_running = True
        self.status_message = "Fetching stream metadata..."
        self.metadata = None

        def task():
            try:
                ydl_opts = {
                    'extract_flat': False, 
                    'skip_download': True,
                    'socket_timeout': 15,
                    'retries': 3,
                    'http_headers': {
                        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                        'Accept-Language': 'en-US,en;q=0.9',
                    }
                }
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    info = ydl.extract_info(url, download=False)
                    self.metadata = {
                        "title": info.get('title', 'Unknown Title'),
                        "duration": info.get('duration_string', '0:00'),
                        "uploader": info.get('uploader', 'Unknown Creator'),
                        "thumbnail": info.get('thumbnail', ''),
                        "description": info.get('description', 'No description available.'),
                    }
                    self.status_message = "Metadata retrieved successfully."
            except Exception as e:
                self.status_message = f"Error fetching info: {str(e)[:35]}..."
            finally:
                self.is_running = False

        self._thread = threading.Thread(target=task)
        self._thread.daemon = True
        self._thread.start()

    def start_download(self, url, asset_type, selected_option, output_folder):
        if self.is_running:
            return
            
        self.is_running = True
        self.progress = 0.0
        self.cancel_requested = False
        self.status_message = f"Downloading highest quality {asset_type}..."
        
        def download_task():
            candidate_path = None
            outtmpl_base = None
            try:
                os.makedirs(output_folder, exist_ok=True)
                
                # Handle Thumbnail Downloads (Simple & Direct via yt-dlp)
                if asset_type == "Thumbnail":
                    target_format = "jpg"
                    if isinstance(selected_option, dict):
                        target_format = selected_option.get("format", "jpg").lower()
                    elif isinstance(selected_option, str):
                        target_format = selected_option.lower()
                    if target_format == "jpeg":
                        target_format = "jpg"

                    temp_opts = {
                        'socket_timeout': 15,
                        'retries': 3,
                        'http_headers': {
                            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                            'Accept-Language': 'en-US,en;q=0.9',
                        }
                    }
                    
                    with yt_dlp.YoutubeDL(temp_opts) as temp_ydl:
                        if self.cancel_requested:
                            raise Exception("Download cancelled by user.")
                        info = temp_ydl.extract_info(url, download=False)
                        raw_title = info.get('title', 'thumbnail')
                        thumb_url = info.get('thumbnail')

                    if not thumb_url:
                        raise Exception("No thumbnail found for this video URL.")

                    safe_title = "".join(c for c in raw_title if c.isalnum() or c in (' ', '_', '-', '[', ']', '(', ')')).strip()
                    if not safe_title:
                        safe_title = "thumbnail"
                    safe_title += "_thumb"

                    base_path = os.path.join(output_folder, safe_title)
                    candidate_path = f"{base_path}.{target_format}"
                    
                    counter = 1
                    while os.path.exists(candidate_path):
                        candidate_path = f"{base_path} ({counter}).{target_format}"
                        counter += 1

                    if self.cancel_requested:
                        raise Exception("Download cancelled by user.")

                    self.status_message = "Downloading thumbnail image..."
                    self.progress = 0.3

                    req = urllib.request.Request(thumb_url, headers=temp_opts['http_headers'])
                    with urllib.request.urlopen(req) as response:
                        img_data = response.read()

                    if self.cancel_requested:
                        raise Exception("Download cancelled by user.")

                    self.progress = 0.7
                    self.status_message = f"Converting thumbnail to {target_format.upper()}..."

                    image = Image.open(io.BytesIO(img_data))
                    if target_format in ["jpg", "jpeg"] and image.mode in ("RGBA", "P"):
                        image = image.convert("RGB")

                    save_fmt = "JPEG" if target_format in ["jpg", "jpeg"] else target_format.upper()
                    image.save(candidate_path, format=save_fmt)

                    self.progress = 1.0
                    self.status_message = "Thumbnail downloaded successfully!"
                    return

                # Handle Subtitles Extraction (Strictly English & Chinese)
                if asset_type == "Subtitles":
                    temp_opts = {
                        'socket_timeout': 15,
                        'retries': 3,
                        'http_headers': {
                            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                            'Accept-Language': 'en-US,en;q=0.9',
                        }
                    }
                    with yt_dlp.YoutubeDL(temp_opts) as temp_ydl:
                        if self.cancel_requested:
                            raise Exception("Download cancelled by user.")
                        info = temp_ydl.extract_info(url, download=False)
                        raw_title = info.get('title', 'subtitles')

                    safe_title = "".join(c for c in raw_title if c.isalnum() or c in (' ', '_', '-', '[', ']', '(', ')')).strip()
                    if not safe_title:
                        safe_title = "subtitles"

                    base_path = os.path.join(output_folder, safe_title)
                    outtmpl_base = base_path
                    template_path = f"{outtmpl_base}.%(ext)s"

                    ydl_opts = {
                        'ffmpeg_location': imageio_ffmpeg.get_ffmpeg_exe(),
                        'outtmpl': template_path,
                        'progress_hooks': [self._progress_hook],
                        'skip_download': True,
                        'writesubs': True,
                        'writeautosubs': True,
                        'sublangs': ['en', 'zh', 'zh-Hans', 'zh-Hant'],
                        'allsubtitles': False,
                        'convert_subs': 'srt',
                        'socket_timeout': 15,
                        'retries': 3,
                        'http_headers': temp_opts['http_headers'],
                    }

                    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                        if self.cancel_requested:
                            raise Exception("Download cancelled by user.")
                        ydl.download([url])

                    # Verify and accept both .srt and .vtt formats
                    allowed_suffixes = (
                        '.en.srt', '.zh.srt', '.zh-Hans.srt', '.zh-Hant.srt', '.en-orig.srt',
                        '.en.vtt', '.zh.vtt', '.zh-Hans.vtt', '.zh-Hant.vtt', '.en-orig.vtt'
                    )
                    found_subtitles = False
                    for fpath in glob.glob(f"{outtmpl_base}.*"):
                        if fpath.endswith(('.srt', '.vtt')):
                            if fpath.endswith(allowed_suffixes):
                                found_subtitles = True
                            else:
                                try:
                                    os.remove(fpath) # Clean up any rogue language files
                                except Exception:
                                    pass

                    if not found_subtitles:
                        raise Exception("No English or Chinese subtitles found for this video.")

                    if self.cancel_requested:
                        raise Exception("Download cancelled by user.")

                    self.progress = 1.0
                    self.status_message = "Subtitles downloaded successfully!"
                    return

                # Determine container format cleanly for Video/Audio
                target_container = "mp4"
                if asset_type == "Audio":
                    if isinstance(selected_option, str) and selected_option.lower() in ["mp3", "m4a", "flac", "wav", "opus"]:
                        target_container = selected_option.lower()
                    elif isinstance(selected_option, dict):
                        target_container = selected_option.get("container", "mp3").lower()
                    else:
                        target_container = "mp3"
                elif isinstance(selected_option, dict):
                    target_container = selected_option.get("container", "mp4").lower()
                elif isinstance(selected_option, str) and selected_option.lower() in ["mp4", "mkv", "webm"]:
                    target_container = selected_option.lower()

                temp_opts = {
                    'socket_timeout': 15,
                    'retries': 3,
                    'http_headers': {
                        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                        'Accept-Language': 'en-US,en;q=0.9',
                    }
                }
                with yt_dlp.YoutubeDL(temp_opts) as temp_ydl:
                    if self.cancel_requested:
                        raise Exception("Download cancelled by user.")
                    info = temp_ydl.extract_info(url, download=False)
                    raw_title = info.get('title', 'downloaded_video')

                safe_title = "".join(c for c in raw_title if c.isalnum() or c in (' ', '_', '-', '[', ']', '(', ')')).strip()
                if not safe_title:
                    safe_title = "downloaded_video"

                base_path = os.path.join(output_folder, safe_title)
                candidate_path = f"{base_path}.{target_container}"
                
                counter = 1
                while os.path.exists(candidate_path):
                    candidate_path = f"{base_path} ({counter}).{target_container}"
                    counter += 1

                outtmpl_base = os.path.splitext(candidate_path)[0]
                template_path = f"{outtmpl_base}.%(ext)s"

                base_ydl_opts = {
                    'ffmpeg_location': imageio_ffmpeg.get_ffmpeg_exe(),
                    'outtmpl': template_path,
                    'progress_hooks': [self._progress_hook],
                    'overwrites': False,
                    'socket_timeout': 15,
                    'retries': 3,
                    'http_headers': temp_opts['http_headers'],
                }

                if asset_type == "Audio":
                    audio_pp = {
                        'key': 'FFmpegExtractAudio',
                        'preferredcodec': target_container,
                    }
                    if target_container in ['mp3', 'm4a', 'opus']:
                        audio_pp['preferredquality'] = '320'

                    ydl_opts = {
                        **base_ydl_opts,
                        'format': 'bestaudio/best',
                        'postprocessors': [audio_pp],
                    }
                else:
                    ydl_opts = {
                        **base_ydl_opts,
                        'format': 'bestvideo+bestaudio/best',
                        'merge_output_format': target_container,
                    }

                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    if self.cancel_requested:
                        raise Exception("Download cancelled by user.")
                    ydl.download([url])

                if self.cancel_requested:
                    raise Exception("Download cancelled by user.")

                self.progress = 1.0
                self.status_message = "Download completed successfully!"
            except Exception as e:
                if "cancelled" in str(e).lower() or self.cancel_requested:
                    self.status_message = "Download cancelled."
                    self.progress = 0.0
                    self.cleanup_partial_files(candidate_path, outtmpl_base)
                else:
                    self.status_message = f"Download error: {str(e)[:45]}"
                    print(f"Full Download Error: {e}")
                    self.progress = 0.0
            finally:
                self.is_running = False
                self.cancel_requested = False

        self._thread = threading.Thread(target=download_task)
        self._thread.daemon = True
        self._thread.start()

    def _progress_hook(self, d):
        if self.cancel_requested:
            raise Exception("Download cancelled by user.")
        if isinstance(d, dict) and d.get('status') == 'downloading':
            try:
                downloaded = d.get('downloaded_bytes', 0)
                total = d.get('total_bytes') or d.get('total_bytes_estimate', 0)
                if total > 0:
                    self.progress = min(0.95, downloaded / total)
            except Exception:
                pass
        elif isinstance(d, dict) and d.get('status') == 'finished':
            self.progress = 1.0
            self.status_message = "Finalizing file..."