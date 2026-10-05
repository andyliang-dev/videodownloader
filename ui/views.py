import pygame
import math
import re
import urllib.request
import io
import os
import shutil  # <--- Added for disk usage calculation
from locales import get_text, TRANSLATIONS
from ui.config import (
    VIRTUAL_WIDTH, VIRTUAL_HEIGHT, BG_DARK, PANEL_BG, PANEL_BORDER,
    TEXT_PRIMARY, TEXT_SECONDARY, ACCENT, ACCENT_GLOW, ACCENT_HOVER,
    SECONDARY_BTN, SECONDARY_HOVER, SUCCESS_COLOR, 
    FONT_TITLE, FONT_SUBTITLE, FONT_MAIN, FONT_SMALL, lerp_color
)



def format_speed(speed_bytes):
    if not speed_bytes or speed_bytes <= 0:
        return ""
    if speed_bytes >= 1024 ** 2:
        return f"{speed_bytes / (1024 ** 2):.1f} MB/s"
    elif speed_bytes >= 1024:
        return f"{speed_bytes / 1024:.1f} KB/s"
    return f"{speed_bytes:.0f} B/s"

class DownloadUI:
    def __init__(self):
        # Layout Rectangles mapped to 1920x1080 virtual canvas space
        self.header_rect = pygame.Rect(120, 30, VIRTUAL_WIDTH - 240, 110)
        self.input_rect = pygame.Rect(120, 165, VIRTUAL_WIDTH - 380, 70)
        self.clear_btn_rect = pygame.Rect(self.input_rect.right - 62, self.input_rect.y + 11, 48, 48)
        self.paste_btn_rect = pygame.Rect(VIRTUAL_WIDTH - 240, 165, 120, 70)
        
        # Start Button
        self.start_btn_rect = pygame.Rect(120, 255, VIRTUAL_WIDTH - 240, 70)

        # Left Column: Tabs & Options (Reduced to 3 tabs: Video, Audio, Thumbnail)
        left_w = 980
        tab_w = left_w / 3
        self.tab_rects = {
            "Video": pygame.Rect(120, 350, tab_w, 56),
            "Audio": pygame.Rect(120 + tab_w, 350, tab_w, 56),
            "Thumbnail": pygame.Rect(120 + tab_w * 2, 350, tab_w, 56)
        }

        # Adjusted panel heights to comfortably accommodate the location selection row
        self.content_panel_rect = pygame.Rect(120, 406, left_w, 200)
        self.location_rect = pygame.Rect(120, 616, left_w, 46)
        self.folder_btn_rect = pygame.Rect(120 + left_w - 110, 621, 100, 36)
        self.download_btn_rect = pygame.Rect(120, 672, left_w, 60)

        # Right Column: Video Preview Panel
        self.preview_panel_rect = pygame.Rect(1130, 350, 670, 382)

        # Bottom Status Panel
        self.status_rect = pygame.Rect(120, 755, VIRTUAL_WIDTH - 240, 120)

        # Animation tracking variables
        self.start_hover_prog = 0.0
        self.download_hover_prog = 0.0
        self.clear_hover_prog = 0.0
        self.paste_hover_prog = 0.0
        self.folder_hover_prog = 0.0
        self.caret_timer = 0.0
        
        # Option hover & click tracking
        self.option_hover_progs = {}
        self.clickable_options = []
        
        # Description scroll tracking
        self.last_desc_area_rect = None

    def update_animations(self, v_mouse, dt):
        self.start_hover_prog += ((1.0 if self.start_btn_rect.collidepoint(v_mouse) else 0.0) - self.start_hover_prog) * (dt * 15)
        self.download_hover_prog += ((1.0 if self.download_btn_rect.collidepoint(v_mouse) else 0.0) - self.download_hover_prog) * (dt * 15)
        self.clear_hover_prog += ((1.0 if self.clear_btn_rect.collidepoint(v_mouse) else 0.0) - self.clear_hover_prog) * (dt * 15)
        self.paste_hover_prog += ((1.0 if self.paste_btn_rect.collidepoint(v_mouse) else 0.0) - self.paste_hover_prog) * (dt * 15)
        self.folder_hover_prog += ((1.0 if self.folder_btn_rect.collidepoint(v_mouse) else 0.0) - self.folder_hover_prog) * (dt * 15)
        self.caret_timer += dt
        
        for opt_key in list(self.option_hover_progs.keys()):
            x, y, w, h = opt_key
            rect = pygame.Rect(x, y, w, h)
            target = 1.0 if rect.collidepoint(v_mouse) else 0.0
            self.option_hover_progs[opt_key] += (target - self.option_hover_progs[opt_key]) * (dt * 15)

    def handle_scroll(self, scroll_y, v_mouse, state):
        """Handle mouse wheel scrolling over the description preview area."""
        if self.last_desc_area_rect and self.last_desc_area_rect.collidepoint(v_mouse):
            metadata = state.get("metadata")
            if metadata:
                desc_text = metadata.get("description", "No description provided.")
                words = desc_text.split()
                scrollbar_width = 6
                desc_w = self.last_desc_area_rect.width
                text_w = desc_w - scrollbar_width - 6 if desc_w > 40 else desc_w

                lines = []
                line = ""
                for word in words:
                    test_line = line + word + " "
                    if FONT_SMALL.size(test_line)[0] < text_w:
                        line = test_line
                    else:
                        if line:
                            lines.append(line.strip())
                        line = word + " "
                if line:
                    lines.append(line.strip())
                if not lines:
                    lines = ["No description provided."]

                line_height = 18
                total_height = len(lines) * line_height
                max_scroll = max(0, total_height - self.last_desc_area_rect.height)

                if max_scroll > 0:
                    current_offset = state.get("desc_scroll_offset", 0.0)
                    scroll_speed = 36  # pixels per scroll tick
                    new_offset = current_offset - (scroll_y * scroll_speed)
                    new_offset = max(0.0, min(float(new_offset), float(max_scroll)))
                    state["desc_scroll_offset"] = new_offset
                    return True
        return False

    def handle_click(self, v_mouse, state):
        """Check if a separated option card or directory selector was clicked."""
        if self.folder_btn_rect.collidepoint(v_mouse):
            try:
                import tkinter as tk
                from tkinter import filedialog
                root = tk.Tk()
                root.withdraw()
                root.attributes("-topmost", True)
                selected_dir = filedialog.askdirectory(title="Select Download Folder")
                root.destroy()
                if selected_dir:
                    state["download_path"] = selected_dir
            except Exception as e:
                print(f"Error opening folder picker: {e}")
            return True

        for rect, category, opt in self.clickable_options:
            if rect.collidepoint(v_mouse):
                if category == "quality":
                    state["selected_quality"] = opt
                elif category == "container":
                    state["selected_container"] = opt
                elif category == "fps":
                    state["selected_fps"] = opt
                elif category == "thumb_res":
                    state["selected_thumb_res"] = opt
                elif category == "thumb_fmt":
                    state["selected_thumb_fmt"] = opt
                else:
                    state["selected_option"] = opt
                return True
        return False

    def draw(self, canvas, state):
        canvas.fill(BG_DARK)
        # Place near the top right of the header or canvas
        self.lang_btn_rect = pygame.Rect(VIRTUAL_WIDTH - 240, 45, 120, 40)

        # Inside draw(self, canvas, state):
        lang = state.get("language", "en")
        

        url_text = state.get("url_text", "")
        current_tab = state.get("current_tab", "Video")
        metadata = state.get("metadata")
        is_fetching = state.get("is_fetching", False)
        is_downloading = state.get("is_downloading", False)
        visual_progress = state.get("visual_progress", 0.0)
        status_message = state.get("status_message", "Ready for deployment.")
        is_focused = state.get("is_input_focused", False)
        cursor_pos = state.get("cursor_pos", len(url_text))
        selection_range = state.get("selection_range", (0, 0))
        download_path = state.get("download_path", os.path.join(os.path.expanduser("~"), "Downloads"))

        # --- 1. Header Panel ---
        pygame.draw.rect(canvas, PANEL_BG, self.header_rect, border_radius=14)
        pygame.draw.rect(canvas, PANEL_BORDER, self.header_rect, 2, border_radius=14)
        
        title_surf = FONT_TITLE.render(get_text("suite_title", lang), True, TEXT_PRIMARY)
        canvas.blit(title_surf, (self.header_rect.x + 28, self.header_rect.y + 18))
        
        subtitle_surf = FONT_SUBTITLE.render(get_text("suite_subtitle", lang), True, TEXT_SECONDARY)
        canvas.blit(subtitle_surf, (self.header_rect.x + 28, self.header_rect.y + 64))

        # --- Language Toggle Button (Placed inside the top right of the header) ---
        self.lang_btn_rect = pygame.Rect(self.header_rect.right - 140, self.header_rect.y + 35, 110, 40)
        toggle_label = "English" if lang == "zh" else "中文"
        
        pygame.draw.rect(canvas, SECONDARY_BTN, self.lang_btn_rect, border_radius=8)
        pygame.draw.rect(canvas, PANEL_BORDER, self.lang_btn_rect, 2, border_radius=8)
        t_surf = FONT_SMALL.render(toggle_label, True, TEXT_PRIMARY)
        canvas.blit(t_surf, t_surf.get_rect(center=self.lang_btn_rect.center))




        # --- 2. URL Input Box ---
        border_color = ACCENT if is_focused else PANEL_BORDER
        pygame.draw.rect(canvas, PANEL_BG, self.input_rect, border_radius=12)
        pygame.draw.rect(canvas, border_color, self.input_rect, 2, border_radius=12)

        max_text_width = self.input_rect.width - 95 if url_text else self.input_rect.width - 40
        text_area_rect = pygame.Rect(self.input_rect.x + 20, self.input_rect.y + 12, max_text_width, self.input_rect.height - 24)
        
        old_clip = canvas.get_clip()
        canvas.set_clip(text_area_rect)

        if not url_text and not is_focused:
            placeholder_surf = FONT_MAIN.render(get_text("url_placeholder", lang), True, (85, 95, 115))
            canvas.blit(placeholder_surf, (text_area_rect.x, text_area_rect.centery - placeholder_surf.get_height() // 2))
        else:
            sel_start, sel_end = selection_range
            if sel_start != sel_end and is_focused:
                min_s, max_s = min(sel_start, sel_end), max(sel_start, sel_end)
                prefix_w = FONT_MAIN.size(url_text[:min_s])[0]
                sel_w = FONT_MAIN.size(url_text[min_s:max_s])[0]
                full_text_w = FONT_MAIN.size(url_text[:cursor_pos])[0]
                scroll_x = max(0, full_text_w - max_text_width + 20) if full_text_w > max_text_width else 0
                sel_rect = pygame.Rect(text_area_rect.x + prefix_w - scroll_x, text_area_rect.y + 6, sel_w, text_area_rect.height - 12)
                pygame.draw.rect(canvas, (60, 60, 110), sel_rect, border_radius=4)

            full_text_w = FONT_MAIN.size(url_text[:cursor_pos])[0]
            scroll_x = max(0, full_text_w - max_text_width + 20) if full_text_w > max_text_width else 0

            text_surf = FONT_MAIN.render(url_text, True, TEXT_PRIMARY)
            canvas.blit(text_surf, (text_area_rect.x - scroll_x, text_area_rect.centery - text_surf.get_height() // 2))

            if is_focused and int(self.caret_timer * 2) % 2 == 0:
                caret_x = text_area_rect.x + full_text_w - scroll_x
                pygame.draw.line(canvas, ACCENT, (caret_x, text_area_rect.centery - 12), (caret_x, text_area_rect.centery + 12), 2)

        canvas.set_clip(old_clip)

        # Clear button
        if url_text:
            clear_bg = lerp_color((30, 30, 42), (55, 55, 75), self.clear_hover_prog)
            pygame.draw.rect(canvas, clear_bg, self.clear_btn_rect, border_radius=10)
            cx, cy = self.clear_btn_rect.centerx, self.clear_btn_rect.centery
            x_color = lerp_color(TEXT_SECONDARY, TEXT_PRIMARY, self.clear_hover_prog)
            pygame.draw.line(canvas, x_color, (cx - 6, cy - 6), (cx + 6, cy + 6), 2)
            pygame.draw.line(canvas, x_color, (cx - 6, cy + 6), (cx + 6, cy - 6), 2)

        # Paste Button
        paste_bg = lerp_color(SECONDARY_BTN, SECONDARY_HOVER, self.paste_hover_prog)
        pygame.draw.rect(canvas, paste_bg, self.paste_btn_rect, border_radius=12)
        pygame.draw.rect(canvas, PANEL_BORDER, self.paste_btn_rect, 2, border_radius=12)
        paste_surf = FONT_MAIN.render(get_text("paste", lang), True, TEXT_PRIMARY)
        canvas.blit(paste_surf, paste_surf.get_rect(center=self.paste_btn_rect.center))

        # --- 3. Start Button ---
        pulse = (math.sin(pygame.time.get_ticks() * 0.004) + 1) / 2
        glow_color = lerp_color(ACCENT, ACCENT_GLOW, pulse * 0.3)
        btn_color = lerp_color(glow_color, ACCENT_HOVER, self.start_hover_prog)
        pygame.draw.rect(canvas, btn_color, self.start_btn_rect, border_radius=12)
        
        start_label = get_text("fetching", lang) if is_fetching else get_text("start_extraction", lang)
        start_surf = FONT_MAIN.render(start_label, True, TEXT_PRIMARY)
        canvas.blit(start_surf, start_surf.get_rect(center=self.start_btn_rect.center))

        # --- 4. Right Column: Video Preview Panel ---
        if metadata or is_fetching:
            pygame.draw.rect(canvas, PANEL_BG, self.preview_panel_rect, border_radius=14)
            pygame.draw.rect(canvas, PANEL_BORDER, self.preview_panel_rect, 2, border_radius=14)

            px, py = self.preview_panel_rect.x + 28, self.preview_panel_rect.y + 24
            canvas.blit(FONT_MAIN.render(get_text("preview_metadata", lang), True, ACCENT), (px, py))

            if is_fetching:
                py += 70
                load_surf = FONT_TITLE.render(get_text("analyzing_url", lang), True, TEXT_SECONDARY)
                canvas.blit(load_surf, load_surf.get_rect(center=(self.preview_panel_rect.centerx, py)))

                py += 42
                sub_load = FONT_SMALL.render(get_text("analyzing_sub", lang), True, TEXT_SECONDARY)
                canvas.blit(sub_load, sub_load.get_rect(center=(self.preview_panel_rect.centerx, py)))

                py += 75
                spinner_center = (self.preview_panel_rect.centerx, py)
                radius = 28
                
                pygame.draw.circle(canvas, SECONDARY_BTN, spinner_center, radius, 4)
                
                t = pygame.time.get_ticks() * 0.006
                start_angle = t
                end_angle = t + math.pi * 1.2
                arc_rect = pygame.Rect(spinner_center[0] - radius, spinner_center[1] - radius, radius * 2, radius * 2)
                pygame.draw.arc(canvas, ACCENT, arc_rect, start_angle, end_angle, 4)

            elif metadata:
                py += 32
                
                max_title_w = self.preview_panel_rect.width - 56
                title_str = metadata.get("title", "Untitled Video")
                
                title_words = title_str.split()
                title_lines = []
                current_line = ""
                for word in title_words:
                    test_l = current_line + word + " "
                    if FONT_MAIN.size(test_l)[0] < max_title_w:
                        current_line = test_l
                    else:
                        if current_line:
                            title_lines.append(current_line.strip())
                        current_line = word + " "
                if current_line:
                    title_lines.append(current_line.strip())
                
                for t_line in title_lines[:2]:
                    t_line_surf = FONT_MAIN.render(t_line, True, TEXT_PRIMARY)
                    canvas.blit(t_line_surf, (px, py))
                    py += 24

                py += 6
                duration_str = get_text("duration_lbl", lang, duration=metadata.get('duration', 'N/A'))
                canvas.blit(FONT_SMALL.render(duration_str, True, TEXT_SECONDARY), (px, py))

                # Thumbnail Box
                py += 28
                thumb_rect = pygame.Rect(px, py, 190, 108)
                
                thumb_url = metadata.get("thumbnail")
                thumb_surf = None
                if thumb_url:
                    if "cached_thumb_url" not in state or state["cached_thumb_url"] != thumb_url:
                        try:
                            req = urllib.request.Request(thumb_url, headers={'User-Agent': 'Mozilla/5.0'})
                            with urllib.request.urlopen(req) as response:
                                img_data = response.read()
                                img_surf = pygame.image.load(io.BytesIO(img_data)).convert()
                                state["cached_thumb_surface"] = pygame.transform.smoothscale(img_surf, (thumb_rect.width, thumb_rect.height))
                                state["cached_thumb_url"] = thumb_url
                        except Exception:
                            state["cached_thumb_surface"] = None

                    thumb_surf = state.get("cached_thumb_surface")

                if thumb_surf:
                    canvas.blit(thumb_surf, thumb_rect.topleft)
                    pygame.draw.rect(canvas, PANEL_BORDER, thumb_rect, 2, border_radius=10)
                else:
                    pygame.draw.rect(canvas, SECONDARY_BTN, thumb_rect, border_radius=10)
                    pygame.draw.rect(canvas, PANEL_BORDER, thumb_rect, 2, border_radius=10)
                    t_lbl = FONT_SMALL.render("Thumbnail", True, TEXT_SECONDARY)
                    canvas.blit(t_lbl, t_lbl.get_rect(center=thumb_rect.center))

                # Description Area (Scrollable Web-like Box)
                desc_x = thumb_rect.right + 18
                desc_w = self.preview_panel_rect.right - desc_x - 28
                canvas.blit(FONT_SMALL.render(get_text("description", lang), True, TEXT_SECONDARY), (desc_x, py))

                desc_area_rect = pygame.Rect(desc_x, py + 22, desc_w, thumb_rect.height - 22)
                self.last_desc_area_rect = desc_area_rect

                # Reset scroll offset when metadata/video changes
                if "cached_desc_title" not in state or state["cached_desc_title"] != metadata.get("title"):
                    state["cached_desc_title"] = metadata.get("title")
                    state["desc_scroll_offset"] = 0.0

                desc_text = metadata.get("description", "No description provided.")
                words = desc_text.split()
                
                scrollbar_width = 6
                text_w = desc_w - scrollbar_width - 6 if desc_w > 40 else desc_w

                lines = []
                line = ""
                for word in words:
                    test_line = line + word + " "
                    if FONT_SMALL.size(test_line)[0] < text_w:
                        line = test_line
                    else:
                        if line:
                            lines.append(line.strip())
                        line = word + " "
                if line:
                    lines.append(line.strip())
                if not lines:
                    lines = ["No description provided."]

                line_height = 18
                total_height = len(lines) * line_height
                max_scroll = max(0, total_height - desc_area_rect.height)

                scroll_offset = state.get("desc_scroll_offset", 0.0)
                scroll_offset = max(0.0, min(float(scroll_offset), float(max_scroll)))
                state["desc_scroll_offset"] = scroll_offset

                old_desc_clip = canvas.get_clip()
                canvas.set_clip(desc_area_rect)

                for i, l_text in enumerate(lines):
                    ly = desc_area_rect.y + (i * line_height) - int(scroll_offset)
                    if ly + line_height > desc_area_rect.y and ly < desc_area_rect.bottom:
                        l_surf = FONT_SMALL.render(l_text, True, TEXT_SECONDARY)
                        canvas.blit(l_surf, (desc_x, ly))

                canvas.set_clip(old_desc_clip)

                # Draw scrollbar if content exceeds height
                if max_scroll > 0:
                    scrollbar_rect = pygame.Rect(desc_area_rect.right - 6, desc_area_rect.y, 6, desc_area_rect.height)
                    pygame.draw.rect(canvas, SECONDARY_BTN, scrollbar_rect, border_radius=3)
                    
                    handle_h = max(20, int(desc_area_rect.height * (desc_area_rect.height / total_height)))
                    handle_y = desc_area_rect.y + int((scroll_offset / max_scroll) * (desc_area_rect.height - handle_h))
                    handle_rect = pygame.Rect(scrollbar_rect.x, handle_y, scrollbar_rect.width, handle_h)
                    pygame.draw.rect(canvas, ACCENT, handle_rect, border_radius=3)

        # --- 5. Left Column: Tabs, Options, Folder Selector, and Download ---
        if metadata and not is_fetching:
            self.clickable_options = []

            # Tabs (Now properly localized)
            for tab_name, rect in self.tab_rects.items():
                is_active = (tab_name == current_tab)
                tab_bg = ACCENT if is_active else SECONDARY_BTN
                pygame.draw.rect(canvas, tab_bg, rect, border_top_left_radius=10, border_top_right_radius=10)
                pygame.draw.rect(canvas, PANEL_BORDER, rect, 2, border_top_left_radius=10, border_top_right_radius=10)
                
                translated_tab_name = get_text(f"{tab_name.lower()}_tab", lang)
                t_surf = FONT_MAIN.render(translated_tab_name, True, TEXT_PRIMARY if is_active else TEXT_SECONDARY)
                if t_surf.get_width() > rect.width - 12:
                    t_surf = FONT_SMALL.render(translated_tab_name, True, TEXT_PRIMARY if is_active else TEXT_SECONDARY)
                canvas.blit(t_surf, t_surf.get_rect(center=rect.center))

            pygame.draw.rect(canvas, PANEL_BG, self.content_panel_rect, border_bottom_left_radius=12, border_bottom_right_radius=12, border_top_right_radius=12)
            pygame.draw.rect(canvas, PANEL_BORDER, self.content_panel_rect, 2, border_bottom_left_radius=12, border_bottom_right_radius=12, border_top_right_radius=12)

            cx, cy = self.content_panel_rect.x + 24, self.content_panel_rect.y + 16

            if current_tab == "Video":
                raw_qualities = metadata.get("video_qualities", ["1080p", "720p", "480p"]) if metadata else ["1080p", "720p"]
                cleaned_qualities = []
                for q in raw_qualities:
                    match = re.search(r'(\d+)[xX](\d+)', str(q))
                    if match:
                        cleaned_qualities.append(f"{match.group(2)}p")
                    else:
                        cleaned_qualities.append(str(q))
                
                cleaned_qualities = sorted(list(set(cleaned_qualities)), key=lambda x: int(re.sub(r'\D', '', x) or 0), reverse=True)
                if not cleaned_qualities:
                    cleaned_qualities = ["1080p", "720p"]

                containers = metadata.get("containers", ["mp4", "mkv"]) if metadata else ["mp4", "mkv"]
                
                # 1. Get selected quality first so we can check its specific available FPS
                sel_q = state.get("selected_quality", cleaned_qualities[0])
                sel_c = state.get("selected_container", containers[0])

                # 2. Pull actual source framerate safely without fake 60fps fallback
                res_fps_map = metadata.get("resolution_fps_map", {}) if metadata else {}
                available_fps = res_fps_map.get(sel_q, metadata.get("fps", [30]))
                
                if isinstance(available_fps, (list, tuple)):
                    fps_options = [f"{f}fps" if not str(f).endswith("fps") else str(f) for f in available_fps]
                else:
                    fps_options = [f"{available_fps}fps" if not str(available_fps).endswith("fps") else str(available_fps)]
                
                if not fps_options:
                    fps_options = ["30fps"]
                

                sel_f = state.get("selected_fps", fps_options[0])
                if sel_f not in fps_options:
                    sel_f = fps_options[0]
                    state["selected_fps"] = sel_f

                # Section 1: Resolution (Displays the highest source resolution and locks to it)
                canvas.blit(FONT_SMALL.render(get_text("resolution", lang), True, TEXT_SECONDARY), (cx, cy))
                rx = cx + 95
                ry = cy - 4
                
                # Get the highest available quality from metadata, fallback to "Best"
                highest_quality = cleaned_qualities[0] if cleaned_qualities else "Best"
                
                # Format it to show the actual resolution with the source label
                display_label = get_text("source", lang)
                card_w = max(130, FONT_SMALL.size(display_label)[0] + 32)

                opt_rect = pygame.Rect(rx, ry, card_w, 36)
                self.clickable_options.append((opt_rect, "quality", highest_quality))

                # Force the state to always use this highest quality
                state["selected_quality"] = highest_quality

                h_key = (opt_rect.x, opt_rect.y, opt_rect.width, opt_rect.height)
                if h_key not in self.option_hover_progs:
                    self.option_hover_progs[h_key] = 0.0
                h_prog = self.option_hover_progs[h_key]

                # Highlight it permanently as the active selection
                bg = lerp_color(ACCENT, ACCENT_HOVER, h_prog)
                pygame.draw.rect(canvas, bg, opt_rect, border_radius=8)
                pygame.draw.rect(canvas, PANEL_BORDER, opt_rect, 2, border_radius=8)

                txt = FONT_SMALL.render(display_label, True, TEXT_PRIMARY)
                canvas.blit(txt, txt.get_rect(center=opt_rect.center))


                # Section 2: Container Format
                cy += 48
                canvas.blit(FONT_SMALL.render(get_text("format", lang), True, TEXT_SECONDARY), (cx, cy))
                rx = cx + 95
                ry = cy - 4
                for c in containers[:3]:
                    is_sel = (c == sel_c)
                    card_w = max(80, FONT_SMALL.size(str(c))[0] + 28)
                    
                    opt_rect = pygame.Rect(rx, ry, card_w, 36)
                    self.clickable_options.append((opt_rect, "container", c))

                    h_key = (opt_rect.x, opt_rect.y, opt_rect.width, opt_rect.height)
                    if h_key not in self.option_hover_progs:
                        self.option_hover_progs[h_key] = 0.0
                    h_prog = self.option_hover_progs[h_key]

                    bg = lerp_color(ACCENT if is_sel else SECONDARY_BTN, ACCENT_HOVER if is_sel else SECONDARY_HOVER, h_prog)
                    pygame.draw.rect(canvas, bg, opt_rect, border_radius=8)
                    pygame.draw.rect(canvas, PANEL_BORDER, opt_rect, 2, border_radius=8)

                    txt = FONT_SMALL.render(str(c), True, TEXT_PRIMARY)
                    canvas.blit(txt, txt.get_rect(center=opt_rect.center))
                    rx += card_w + 12

                # Section 3: Frame Rate
                cy += 48
                canvas.blit(FONT_SMALL.render(get_text("framerate", lang), True, TEXT_SECONDARY), (cx, cy))
                rx = cx + 95
                ry = cy - 4
                for i, f in enumerate(fps_options[:3]):
                    is_sel = (f == sel_f)
                    display_label = get_text("source", lang) if i == 0 else str(f)
                    card_w = max(95, FONT_SMALL.size(display_label)[0] + 28)

                    opt_rect = pygame.Rect(rx, ry, card_w, 36)
                    self.clickable_options.append((opt_rect, "fps", f))

                    h_key = (opt_rect.x, opt_rect.y, opt_rect.width, opt_rect.height)
                    if h_key not in self.option_hover_progs:
                        self.option_hover_progs[h_key] = 0.0
                    h_prog = self.option_hover_progs[h_key]

                    bg = lerp_color(ACCENT if is_sel else SECONDARY_BTN, ACCENT_HOVER if is_sel else SECONDARY_HOVER, h_prog)
                    pygame.draw.rect(canvas, bg, opt_rect, border_radius=8)
                    pygame.draw.rect(canvas, PANEL_BORDER, opt_rect, 2, border_radius=8)

                    txt = FONT_SMALL.render(display_label, True, TEXT_PRIMARY)
                    canvas.blit(txt, txt.get_rect(center=opt_rect.center))
                    rx += card_w + 12

            elif current_tab == "Thumbnail":
                # Stripped away all non-source options; only keeping the true Max Source resolution option
                capped_thumb_opts = ["Source"]
                thumb_formats = ["jpg", "png", "webp"]

                sel_thumb_res = "Source"
                state["selected_thumb_res"] = sel_thumb_res

                sel_thumb_fmt = state.get("selected_thumb_fmt", "jpg")
                if sel_thumb_fmt not in thumb_formats:
                    sel_thumb_fmt = "jpg"
                    state["selected_thumb_fmt"] = sel_thumb_fmt

                # Section 1: Resolution (Localized)
                canvas.blit(FONT_SMALL.render(get_text("resolution", lang), True, TEXT_SECONDARY), (cx, cy))
                rx = cx + 95
                ry = cy - 4
                
                display_label = get_text("source", lang)
                card_w = max(110, FONT_SMALL.size(display_label)[0] + 28)

                opt_rect = pygame.Rect(rx, ry, card_w, 36)
                self.clickable_options.append((opt_rect, "thumb_res", display_label))

                h_key = (opt_rect.x, opt_rect.y, opt_rect.width, opt_rect.height)
                if h_key not in self.option_hover_progs:
                    self.option_hover_progs[h_key] = 0.0
                h_prog = self.option_hover_progs[h_key]

                bg = lerp_color(ACCENT, ACCENT_HOVER, h_prog)
                pygame.draw.rect(canvas, bg, opt_rect, border_radius=8)
                pygame.draw.rect(canvas, PANEL_BORDER, opt_rect, 2, border_radius=8)

                txt = FONT_SMALL.render(display_label, True, TEXT_PRIMARY)
                canvas.blit(txt, txt.get_rect(center=opt_rect.center))

                # Section 2: Format (Localized)
                cy += 48
                canvas.blit(FONT_SMALL.render(get_text("format", lang), True, TEXT_SECONDARY), (cx, cy))
                rx = cx + 95
                ry = cy - 4
                for fmt in thumb_formats:
                    is_sel = (fmt == sel_thumb_fmt)
                    card_w = max(80, FONT_SMALL.size(str(fmt))[0] + 28)

                    opt_rect = pygame.Rect(rx, ry, card_w, 36)
                    self.clickable_options.append((opt_rect, "thumb_fmt", fmt))

                    h_key = (opt_rect.x, opt_rect.y, opt_rect.width, opt_rect.height)
                    if h_key not in self.option_hover_progs:
                        self.option_hover_progs[h_key] = 0.0
                    h_prog = self.option_hover_progs[h_key]

                    bg = lerp_color(ACCENT if is_sel else SECONDARY_BTN, ACCENT_HOVER if is_sel else SECONDARY_HOVER, h_prog)
                    pygame.draw.rect(canvas, bg, opt_rect, border_radius=8)
                    pygame.draw.rect(canvas, PANEL_BORDER, opt_rect, 2, border_radius=8)

                    txt = FONT_SMALL.render(str(fmt), True, TEXT_PRIMARY)
                    canvas.blit(txt, txt.get_rect(center=opt_rect.center))
                    rx += card_w + 12

            else:
                # Fallback for Audio / Subtitles tabs (Fully localized)
                prompt_key = f"select_{current_tab.lower()}_option"
                prompt_text = get_text(prompt_key, lang)
                canvas.blit(FONT_MAIN.render(prompt_text, True, TEXT_SECONDARY), (cx, cy))
                options = []
                if metadata:
                    if current_tab == "Audio":
                        options = metadata.get("audio_formats", ["mp3", "m4a", "flac", "wav", "opus"])
                    elif current_tab == "Subtitles":
                        options = ["English", "Chinese (Simplified)", "Chinese (Traditional)"]
                    else:
                        options = metadata.get("subtitles", ["English"])
                else:
                    options = ["Loading configuration..."]

                # Ensure a valid default selection exists when switching tabs
                selected_opt = state.get("selected_option")
                if not selected_opt or selected_opt not in options:
                    selected_opt = options[0] if options else ""
                    state["selected_option"] = selected_opt

                ox, oy = cx, cy + 40
                card_h = 46

                for opt in options:
                    is_selected = (opt == selected_opt)
                    card_w = max(200, FONT_MAIN.size(str(opt))[0] + 32)
                    opt_rect = pygame.Rect(ox, oy, card_w, card_h)
                    self.clickable_options.append((opt_rect, "general", opt))

                    hover_key = (opt_rect.x, opt_rect.y, opt_rect.width, opt_rect.height)
                    if hover_key not in self.option_hover_progs:
                        self.option_hover_progs[hover_key] = 0.0
                    h_prog = self.option_hover_progs[hover_key]

                    opt_bg = lerp_color(ACCENT if is_selected else SECONDARY_BTN, ACCENT_HOVER if is_selected else SECONDARY_HOVER, h_prog)
                    pygame.draw.rect(canvas, opt_bg, opt_rect, border_radius=10)
                    pygame.draw.rect(canvas, PANEL_BORDER, opt_rect, 2, border_radius=10)

                    opt_surf = FONT_MAIN.render(str(opt), True, TEXT_PRIMARY)
                    canvas.blit(opt_surf, opt_surf.get_rect(center=opt_rect.center))

                    ox += card_w + 18
                    if ox > self.content_panel_rect.right - card_w:
                        ox = cx
                        oy += 54

            # --- Download Folder Selector Bar (With Free Disk Space Indicator) ---
            pygame.draw.rect(canvas, PANEL_BG, self.location_rect, border_radius=10)
            pygame.draw.rect(canvas, PANEL_BORDER, self.location_rect, 2, border_radius=10)

            loc_lbl = FONT_SMALL.render(get_text("save_to", lang), True, TEXT_SECONDARY)
            canvas.blit(loc_lbl, (self.location_rect.x + 16, self.location_rect.centery - loc_lbl.get_height() // 2))

            # Calculate Free Disk Space on the target drive
            try:
                check_path = download_path if os.path.exists(download_path) else (os.path.splitdrive(download_path)[0] or "/")
                usage = shutil.disk_usage(check_path)
                free_bytes = usage.free
                if free_bytes >= 1024 ** 4:
                    space_str = get_text("disk_tb", lang, val=free_bytes / (1024 ** 4))
                elif free_bytes >= 1024 ** 3:
                    space_str = get_text("disk_gb", lang, val=free_bytes / (1024 ** 3))
                else:
                    space_str = get_text("disk_mb", lang, val=free_bytes / (1024 ** 2))
            except Exception:
                space_str = get_text("disk_na", lang)

            space_surf = FONT_SMALL.render(space_str, True, SUCCESS_COLOR if "N/A" not in space_str and "不可用" not in space_str else TEXT_SECONDARY)
            browse_left = self.folder_btn_rect.x
            space_x = browse_left - space_surf.get_width() - 16
            
            # Render Free Space Indicator
            canvas.blit(space_surf, (space_x, self.location_rect.centery - space_surf.get_height() // 2))

            # Truncate long path strings dynamically so they never overlap the free space text
            max_p_width = space_x - (self.location_rect.x + 95) - 12
            disp_path = download_path
            if FONT_SMALL.size(disp_path)[0] > max_p_width:
                while len(disp_path) > 5 and FONT_SMALL.size("..." + disp_path)[0] > max_p_width:
                    disp_path = disp_path[1:]
                disp_path = "..." + disp_path

            path_surf = FONT_SMALL.render(disp_path, True, TEXT_PRIMARY)
            canvas.blit(path_surf, (self.location_rect.x + 95, self.location_rect.centery - path_surf.get_height() // 2))

            # Folder Choose Button
            f_bg = lerp_color(SECONDARY_BTN, SECONDARY_HOVER, self.folder_hover_prog)
            pygame.draw.rect(canvas, f_bg, self.folder_btn_rect, border_radius=8)
            pygame.draw.rect(canvas, PANEL_BORDER, self.folder_btn_rect, 2, border_radius=8)
            
            f_txt = FONT_SMALL.render(get_text("browse", lang), True, TEXT_PRIMARY)
            canvas.blit(f_txt, f_txt.get_rect(center=self.folder_btn_rect.center))

            # --- Download / Cancel Button ---
            is_downloading = state.get("is_downloading", False) or state.get("is_running", False)
            d_glow = (math.sin(pygame.time.get_ticks() * 0.004) + 1) / 2

            # Get the lowercase or uppercase tab name depending on your preference
            tab_translated = get_text(f"{current_tab.lower()}_tab", lang)
            
            if is_downloading:
                cancel_color = (180, 50, 50)
                cancel_hover = (210, 70, 70)
                final_btn_color = lerp_color(cancel_color, cancel_hover, self.download_hover_prog)
                d_label = get_text("cancel_download", lang, tab=tab_translated)
            else:
                d_color = lerp_color(ACCENT, ACCENT_GLOW, d_glow * 0.3)
                final_btn_color = lerp_color(d_color, ACCENT_HOVER, self.download_hover_prog)
                d_label = get_text("download_now", lang, tab=tab_translated)

            pygame.draw.rect(canvas, final_btn_color, self.download_btn_rect, border_radius=12)
            d_surf = FONT_MAIN.render(d_label, True, TEXT_PRIMARY)
            canvas.blit(d_surf, d_surf.get_rect(center=self.download_btn_rect.center))

        # --- 6. Status & Progress Panel ---
        if metadata or is_fetching or is_downloading:
            pygame.draw.rect(canvas, PANEL_BG, self.status_rect, border_radius=12)
            pygame.draw.rect(canvas, PANEL_BORDER, self.status_rect, 2, border_radius=12)
            
            # --- Format status message and download speed ---
            speed_val = state.get("download_speed", 0.0)
            speed_str = ""
            if is_downloading and speed_val > 0:
                if speed_val >= 1024 ** 2:
                    speed_str = f" • {speed_val / (1024 ** 2):.1f} MB/s"
                elif speed_val >= 1024:
                    speed_str = f" • {speed_val / 1024:.1f} KB/s"
                else:
                    speed_str = f" • {speed_val:.0f} B/s"

            prefix = get_text("status_prefix", lang)
            
            # Safely check if the key exists, and call get_text safely without keyword args
            translations_dict = TRANSLATIONS.get(lang, {})
            if status_message in translations_dict:
                text_template = translations_dict[status_message]
                # If the translation template uses placeholders like {asset_type}, handle or fall back safely
                try:
                    translated_status = text_template.format(asset_type="")
                except KeyError:
                    translated_status = text_template
            else:
                translated_status = status_message

            if is_downloading or is_fetching:
                status_text_str = f"{prefix}{translated_status} ({int(visual_progress * 100)}%{speed_str})"
            else:
                status_text_str = f"{prefix}{translated_status}"

            canvas.blit(FONT_MAIN.render(status_text_str, True, TEXT_SECONDARY), (self.status_rect.x + 28, self.status_rect.y + 20))

            bar_rect = pygame.Rect(self.status_rect.x + 28, self.status_rect.y + 64, self.status_rect.width - 56, 22)
            pygame.draw.rect(canvas, SECONDARY_BTN, bar_rect, border_radius=11)
            
            if visual_progress > 0.001:
                filled_w = int(bar_rect.width * visual_progress)
                fill_rect = pygame.Rect(bar_rect.x, bar_rect.y, max(22, filled_w), bar_rect.height)
                # Only turn green when visual progress is fully at 1.0 (or check an explicit completion state if available)
                is_fully_complete = visual_progress >= 1.0 and not state.get("is_finalising", False)
                pygame.draw.rect(canvas, SUCCESS_COLOR if is_fully_complete else ACCENT, fill_rect, border_radius=11)