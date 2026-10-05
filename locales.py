# locales.py

TRANSLATIONS = {
    "en": {
        "status_thumbnail_downloading": "Downloading thumbnail...",
        "status_thumbnail_success": "Thumbnail downloaded successfully!",
        "duration": "Duration",
        "select_audio_option": "Select Audio Option:",
        "select_subtitles_option": "Select Subtitles Option:",
        # ... existing strings ...
        "status_fetching": "Fetching stream metadata...",
        "status_metadata_success": "Metadata retrieved successfully.",
        "status_downloading": "Downloading highest quality {asset_type}...",
        "status_download_success": "Download completed successfully!",
        "status_cancelled": "Download cancelled.",
        # ... existing entries ...
        "status_finalizing": "Finalizing file...",
        "status_cancelling": "Cancelling download...",
        "status_download_complete": "Download completed successfully!",








        "suite_title": "YOUTUBE MEDIA SUITE",
        "suite_subtitle": "High-performance video extraction & conversion engine",
        "url_placeholder": "Paste target video or playlist URL here...",
        "paste": "Paste",
        "start_extraction": "Start Extraction",
        "fetching": "FETCHING METADATA...",
        "preview_metadata": "VIDEO PREVIEW METADATA",

                # In "en":
        "analyzing_url": "Analyzing target URL...",
        "analyzing_sub": "Extracting video headers, streams, and format configurations...",




        # ... existing strings ...
        "duration_lbl": "Duration: {duration}",
        "select_option": "Select {tab} Option:",
        "disk_tb": "{val:.1f} TB free",
        "disk_gb": "{val:.1f} GB free",
        "disk_mb": "{val:.1f} MB free",
        "disk_na": "Disk space N/A",
        "status_prefix": "Status: ",
        "ready_deployment": "Ready for deployment.",








        "video_tab": "Video",
        "audio_tab": "Audio",
        "thumbnail_tab": "Thumbnail",
        "subtitles_tab": "Subtitles",
        "resolution": "Resolution:",
        "format": "Format:",
        "framerate": "Framerate:",
        "description": "Description:",
        "save_to": "Save To:",
        "browse": "Browse...",
        "source": "Source",
        "status_ready": "Ready for deployment.",
        "cancel_download": "CANCEL {tab} DOWNLOAD",
        "download_now": "DOWNLOAD {tab} NOW",
        "analyzing": "Analyzing target URL...",
        "analyzing_sub": "Extracting video headers, streams, and format configurations...",
        "no_desc": "No description provided.",
        "thumbnail_lbl": "Thumbnail",
    },
    "zh": {
        "status_thumbnail_downloading": "正在下载缩略图...",
        "status_thumbnail_success": "缩略图下载成功！",
        "duration": "时长",
        "select_audio_option": "选择音频选项:",
        "select_subtitles_option": "选择字幕选项:",
        # ... existing strings ...
        "status_fetching": "正在获取流媒体元数据...",
        "status_metadata_success": "元数据获取成功。",
        "status_downloading": "正在下载最高质量的 {asset_type}...",
        "status_download_success": "下载成功完成！",
        "status_cancelled": "下载已取消。",
        # ... existing entries ...
        "status_finalizing": "正在完成文件封装...",
        "status_cancelling": "正在取消下载...",
        "status_download_complete": "下载成功完成！",



        "suite_title": "YouTube 媒体套件",
        "suite_subtitle": "高性能视频提取与转换引擎",
        "url_placeholder": "在此处粘贴目标视频或播放列表链接...",
        "paste": "粘贴",
        "start_extraction": "开始提取",
        "fetching": "正在获取元数据...",
        "preview_metadata": "视频预览元数据",

                # In "zh":
        "analyzing_url": "正在分析目标链接...",
        "analyzing_sub": "正在提取视频标头、流和格式配置...",




        # ... existing strings ...
        "duration_lbl": "时长：{duration}",
        "select_option": "选择{tab}选项：",
        "disk_tb": "{val:.1f} TB 可用",
        "disk_gb": "{val:.1f} GB 可用",
        "disk_mb": "{val:.1f} MB 可用",
        "disk_na": "磁盘空间不可用",
        "status_prefix": "状态：",
        "ready_deployment": "准备就绪。",





        # ... existing strings ...
        "video_tab": "视频",
        "audio_tab": "音频",
        "thumbnail_tab": "缩略图",
        "subtitles_tab": "字幕",
        "resolution": "分辨率：",
        "format": "格式：",
        "framerate": "帧率：",
        "description": "简介：",
        "save_to": "保存到：",
        "browse": "浏览...",
        "source": "原画",
        "status_ready": "准备就绪。",
        # ... existing strings ...
        "cancel_download": "取消{tab}下载",
        "download_now": "立即下载{tab}",
        "analyzing": "正在分析目标链接...",
        "analyzing_sub": "正在提取视频标头、流和格式配置...",
        "no_desc": "未提供简介。",
        "thumbnail_lbl": "封面",
    }
}

def get_text(key, lang="en", **kwargs):
    """Retrieve text by key and language, supporting dynamic formatting arguments."""
    lang_dict = TRANSLATIONS.get(lang, TRANSLATIONS["en"])
    text_template = lang_dict.get(key, TRANSLATIONS["en"].get(key, key))
    return text_template.format(**kwargs)