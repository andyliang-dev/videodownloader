import pygame

# Initialize font module
pygame.font.init()

# High-resolution virtual canvas dimensions (16:9 ratio)
VIRTUAL_WIDTH = 1920
VIRTUAL_HEIGHT = 1080

# --- Color Palette (Modern Dark Theme / Enterprise Suite) ---
BG_DARK = (15, 17, 23)
PANEL_BG = (22, 27, 34)
PANEL_BORDER = (48, 54, 61)
TEXT_PRIMARY = (240, 246, 252)
TEXT_SECONDARY = (139, 148, 158)
ACCENT = (99, 102, 241)        # Vibrant Indigo
ACCENT_GLOW = (129, 140, 248)
ACCENT_HOVER = (79, 70, 229)
SECONDARY_BTN = (33, 38, 45)
SECONDARY_HOVER = (44, 51, 60)
SUCCESS_COLOR = (46, 160, 67)

# --- Scaled-Up Typography (Bigger & Clearer) ---
def get_best_font(size, bold=False):
    # Added Chinese-compatible system fonts to the very front of the priority list
    font_priorities = [
        "Microsoft YaHei", 
        "PingFang SC", 
        "WenQuanYi Micro Hei", 
        "Segoe UI", 
        "Inter", 
        "Arial", 
        "Helvetica"
    ]
    for name in font_priorities:
        try:
            return pygame.font.SysFont(name, size, bold=bold)
        except Exception:
            continue
    return pygame.font.Font(None, size)

# Increased font sizes across all elements for high legibility
FONT_TITLE = get_best_font(42, bold=True)
FONT_SUBTITLE = get_best_font(24, bold=False)
FONT_MAIN = get_best_font(28, bold=False)     # Used for inputs and primary buttons
FONT_SMALL = get_best_font(22, bold=False)    # Used for secondary labels and paths

# --- Utility Color Lerp Helper ---
def lerp_color(c1, c2, t):
    t = max(0.0, min(1.0, t))
    return (
        int(c1[0] + (c2[0] - c1[0]) * t),
        int(c1[1] + (c2[1] - c1[1]) * t),
        int(c1[2] + (c2[2] - c1[2]) * t)
    )