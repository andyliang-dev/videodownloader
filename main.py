import pygame
import sys
from ui.config import VIRTUAL_WIDTH, VIRTUAL_HEIGHT
from ui.views import DownloadUI
from logic.worker import DownloadWorker
import folder_memory

pygame.init()
pygame.key.set_repeat(400, 50)

WINDOW_WIDTH, WINDOW_HEIGHT = 1280, 720
screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.RESIZABLE)
pygame.display.set_caption("YouTube Pro Downloader - Enterprise Suite")

canvas = pygame.Surface((VIRTUAL_WIDTH, VIRTUAL_HEIGHT))
clock = pygame.time.Clock()

ui = DownloadUI()
worker = DownloadWorker()

# Load the saved preference on startup
initial_folder = folder_memory.load_saved_folder()
initial_lang = folder_memory.load_saved_language()

app_state = {
    "url_text": "",
    "language": initial_lang,  # <--- Default language state
    "selected_folder": initial_folder,
    "download_path": initial_folder,
    "current_tab": "Video",
    "selected_quality": "1080p",
    "selected_container": "mp4",
    "selected_fps": "30fps",
    "selected_thumb_res": "Source",
    "selected_thumb_fmt": "jpg",
    "selected_option": "",
    "visual_progress": 0.0,
    "download_speed": 0.0,  # <--- 1. Added download speed to app_state
    "is_fetching": False,
    "is_downloading": False,
    "status_message": "Ready for deployment.",
    "is_input_focused": False,
    "cursor_pos": 0,
    "selection_range": (0, 0),
    "metadata": None
}

def get_clipboard_text():
    try:
        text = pygame.scrap.get_text()
        if text:
            return text.strip()
    except Exception:
        pass
    return ""

running = True
while running:
    dt = clock.tick(60) / 1000.0
    
    scale_x = VIRTUAL_WIDTH / WINDOW_WIDTH if WINDOW_WIDTH > 0 else 1
    scale_y = VIRTUAL_HEIGHT / WINDOW_HEIGHT if WINDOW_HEIGHT > 0 else 1

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
            
        elif event.type == pygame.VIDEORESIZE:
            WINDOW_WIDTH, WINDOW_HEIGHT = event.w, event.h
            if WINDOW_WIDTH > 0 and WINDOW_HEIGHT > 0:
                screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.RESIZABLE)

        elif event.type == pygame.MOUSEWHEEL:
            real_mouse = pygame.mouse.get_pos()
            v_mouse = (int(real_mouse[0] * scale_x), int(real_mouse[1] * scale_y))
            ui.handle_scroll(event.y, v_mouse, app_state)
                
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                real_mouse = pygame.mouse.get_pos()
                v_mouse = (int(real_mouse[0] * scale_x), int(real_mouse[1] * scale_y))
                
                # Check Clear Button
                if app_state["url_text"] and ui.clear_btn_rect.collidepoint(v_mouse):
                    app_state["url_text"] = ""
                    app_state["cursor_pos"] = 0
                    app_state["selection_range"] = (0, 0)
                    app_state["is_input_focused"] = True
                # Check Input Box Focus
                elif ui.input_rect.collidepoint(v_mouse):
                    app_state["is_input_focused"] = True
                    app_state["cursor_pos"] = len(app_state["url_text"])
                    app_state["selection_range"] = (0, len(app_state["url_text"]))
                # Check Paste Button
                elif ui.paste_btn_rect.collidepoint(v_mouse):
                    app_state["is_input_focused"] = True
                    clip = get_clipboard_text()
                    if clip:
                        pos = app_state["cursor_pos"]
                        app_state["url_text"] = app_state["url_text"][:pos] + clip + app_state["url_text"][pos:]
                        app_state["cursor_pos"] += len(clip)
                        app_state["selection_range"] = (app_state["cursor_pos"], app_state["cursor_pos"])


                # Check language button
                elif ui.lang_btn_rect.collidepoint(v_mouse):
                    app_state["language"] = "zh" if app_state["language"] == "en" else "en"
                    folder_memory.save_language_preference(app_state["language"]) # <--- Save preference immediately

                    
                # Check Start Button
                elif ui.start_btn_rect.collidepoint(v_mouse) and not worker.get_state()["is_running"]:
                    app_state["is_input_focused"] = False
                    if app_state["url_text"].strip():
                        app_state["is_fetching"] = True
                        worker.fetch_metadata(app_state["url_text"])
                else:
                    # Check Tabs, Option Cards, and Download Button if metadata / fetching view is open
                    if app_state["metadata"] or app_state["is_fetching"]:
                        tab_clicked = False
                        for tab_name, rect in ui.tab_rects.items():
                            if rect.collidepoint(v_mouse):
                                tab_clicked = True
                                app_state["current_tab"] = tab_name
                                if app_state["metadata"]:
                                    if tab_name == "Video":
                                        q_opts = app_state["metadata"].get("video_qualities", ["1080p"])
                                        c_opts = app_state["metadata"].get("containers", ["mp4"])
                                        app_state["selected_quality"] = q_opts[0] if q_opts else "1080p"
                                        app_state["selected_container"] = c_opts[0] if c_opts else "mp4"
                                        app_state["selected_fps"] = "60fps" if app_state["metadata"].get("fps", 30) >= 60 else "30fps"
                                    elif tab_name == "Audio":
                                        opts = app_state["metadata"].get("audio_formats", ["mp3", "m4a", "flac", "wav", "opus"])
                                        app_state["selected_option"] = opts[0] if opts else "mp3"
                                    elif tab_name == "Thumbnail":
                                        opts = app_state["metadata"].get("thumbnail_qualities", ["Source"])
                                        app_state["selected_thumb_res"] = opts[0] if opts else "Source"
                                        app_state["selected_thumb_fmt"] = "jpg"
                                    else:
                                        opts = app_state["metadata"].get("subtitles", ["English"])
                                        app_state["selected_option"] = opts[0] if opts else "English"
                        
                        # Check if a separated option card was clicked
                        option_clicked = ui.handle_click(v_mouse, app_state)

                        if not tab_clicked and not option_clicked and app_state["metadata"] and ui.download_btn_rect.collidepoint(v_mouse):
                            if worker.get_state()["is_running"]:
                                worker.cancel_download()
                            else:
                                # Bundle payload based on current tab type
                                if app_state["current_tab"] == "Video":
                                    download_payload = {
                                        "quality": app_state["selected_quality"],
                                        "container": app_state["selected_container"],
                                        "fps": app_state["selected_fps"]
                                    }
                                elif app_state["current_tab"] == "Thumbnail":
                                    download_payload = {
                                        "resolution": app_state.get("selected_thumb_res", "Source"),
                                        "format": app_state.get("selected_thumb_fmt", "jpg")
                                    }
                                else:
                                    download_payload = app_state["selected_option"]

                                target_folder = app_state.get("download_path", app_state.get("selected_folder", "C:/Downloads"))

                                # SAVE TO MEMORY RIGHT HERE:
                                folder_memory.save_folder_preference(target_folder)

                                worker.start_download(
                                    app_state["url_text"], 
                                    app_state["current_tab"], 
                                    download_payload, 
                                    target_folder
                                )
                        elif not tab_clicked and not option_clicked:
                            app_state["is_input_focused"] = False
                    else:
                        app_state["is_input_focused"] = False

        elif event.type == pygame.KEYDOWN and app_state["is_input_focused"]:
            mods = pygame.key.get_mods()
            is_ctrl = mods & pygame.KMOD_CTRL

            if is_ctrl and event.key == pygame.K_v:
                clip = get_clipboard_text()
                if clip:
                    pos = app_state["cursor_pos"]
                    app_state["url_text"] = app_state["url_text"][:pos] + clip + app_state["url_text"][pos:]
                    app_state["cursor_pos"] += len(clip)
                    app_state["selection_range"] = (app_state["cursor_pos"], app_state["cursor_pos"])
            elif is_ctrl and event.key == pygame.K_a:
                app_state["selection_range"] = (0, len(app_state["url_text"]))
                app_state["cursor_pos"] = len(app_state["url_text"])
            elif event.key == pygame.K_BACKSPACE:
                s_start, s_end = app_state["selection_range"]
                if s_start != s_end:
                    mn, mx = min(s_start, s_end), max(s_start, s_end)
                    app_state["url_text"] = app_state["url_text"][:mn] + app_state["url_text"][mx:]
                    app_state["cursor_pos"] = mn
                    app_state["selection_range"] = (mn, mn)
                elif app_state["cursor_pos"] > 0:
                    pos = app_state["cursor_pos"]
                    app_state["url_text"] = app_state["url_text"][:pos-1] + app_state["url_text"][pos:]
                    app_state["cursor_pos"] -= 1
                    app_state["selection_range"] = (app_state["cursor_pos"], app_state["cursor_pos"])
            elif event.key == pygame.K_RETURN:
                app_state["is_input_focused"] = False
            else:
                if event.unicode and ord(event.unicode) >= 32:
                    pos = app_state["cursor_pos"]
                    app_state["url_text"] = app_state["url_text"][:pos] + event.unicode + app_state["url_text"][pos:]
                    app_state["cursor_pos"] += 1
                    app_state["selection_range"] = (app_state["cursor_pos"], app_state["cursor_pos"])

    if WINDOW_WIDTH <= 0 or WINDOW_HEIGHT <= 0:
        continue

    worker_state = worker.get_state()
    app_state["is_running"] = worker_state["is_running"]
    app_state["status_message"] = worker_state["status_message"]
    app_state["download_speed"] = worker_state.get("download_speed", 0.0)  # <--- 2. Pull speed from worker state
    
    if worker_state["metadata"]:
        app_state["metadata"] = worker_state["metadata"]
        app_state["is_fetching"] = False
        
        # Initialize defaults upon first successful fetch
        if not app_state["selected_quality"]:
            v_opts = app_state["metadata"].get("video_qualities", ["1080p"])
            c_opts = app_state["metadata"].get("containers", ["mp4"])
            src_fps = app_state["metadata"].get("fps", 30)
            
            app_state["selected_quality"] = v_opts[0] if v_opts else "1080p"
            app_state["selected_container"] = c_opts[0] if c_opts else "mp4"
            app_state["selected_fps"] = "60fps" if src_fps >= 60 else "30fps"
            
            t_opts = app_state["metadata"].get("thumbnail_qualities", ["Source"])
            app_state["selected_thumb_res"] = t_opts[0] if t_opts else "Source"
            app_state["selected_thumb_fmt"] = "jpg"

    app_state["visual_progress"] += (worker_state["progress"] - app_state["visual_progress"]) * (dt * 10)

    real_mouse = pygame.mouse.get_pos()
    v_mouse = (int(real_mouse[0] * scale_x), int(real_mouse[1] * scale_y))

    ui.update_animations(v_mouse, dt)
    ui.draw(canvas, app_state)

    scaled_canvas = pygame.transform.smoothscale(canvas, (WINDOW_WIDTH, WINDOW_HEIGHT))
    screen.blit(scaled_canvas, (0, 0))
    pygame.display.flip()

pygame.quit()
sys.exit()