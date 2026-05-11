"""Individual UI components for CLI rendering."""
import curses
from typing import List


def draw_menu(stdscr, height: int, width: int, wpm: int, 
              index: int, total: int, config) -> None:
    """Draw the help/menu overlay."""
    menu_items = [
        ("SPEEDREAD - Help & Controls", None),
        ("", None),
        ("NAVIGATION", None),
        ("  Space     Start / Restart reading", None),
        ("  p         Pause / Resume", None),
        ("  b / f     Jump back / forward 10 chunks", None),
        ("  h / l     Jump back / forward 1 chunk", None),
        ("  g / G     Go to start / end", None),
        ("", None),
        ("SPEED CONTROL", None),
        ("  Up/Right  Speed up (+25 WPM)", None),
        ("  Down/Left Slow down (-25 WPM)", None),
        ("  0-9       Set speed preset", None),
        ("", None),
        ("DISPLAY", None),
        ("  m         Toggle this menu", None),
        ("  v         Cycle display mode", None),
        ("  c         Toggle context preview", None),
        ("", None),
        ("QUIT", None),
        ("  q / Esc   Quit (saves progress)", None),
        ("", None),
        (f"Current: Mode={config.display_mode} | "
         f"WPM={wpm} | Chunk={index}/{total}", None),
    ]
    
    menu_height = len(menu_items) + 4
    menu_width = 50
    start_y = max(0, (height - menu_height) // 2)
    start_x = max(0, (width - menu_width) // 2)
    
    # Draw border
    try:
        for y in range(start_y, start_y + menu_height):
            stdscr.addstr(y, start_x, '│')
            stdscr.addstr(y, start_x + menu_width - 1, '│')
        stdscr.addstr(start_y, start_x, '┌' + '─' * (menu_width - 2) + '┐')
        stdscr.addstr(start_y + menu_height - 1, start_x, 
                      '└' + '─' * (menu_width - 2) + '┘')
    except curses.error:
        pass
    
    for i, (text, _) in enumerate(menu_items):
        y = start_y + 1 + i
        if y >= height - 1:
            break
        if text.startswith("  ") or text == "":
            attr = curses.A_NORMAL
        elif text.isupper() or text.endswith(":"):
            attr = curses.A_BOLD
        else:
            attr = curses.A_NORMAL
        try:
            stdscr.addstr(y, start_x + 2, text[:menu_width - 4], attr)
        except curses.error:
            pass


def draw_progress_bar(stdscr, height: int, width: int, 
                      index: int, total: int, color_progress, color_status) -> None:
    """Draw a progress bar at the bottom."""
    if total == 0:
        return
    
    bar_width = width - 4
    progress = index / total if total > 0 else 0
    filled = int(bar_width * progress)
    
    y = height - 2
    bar = '█' * filled + '░' * (bar_width - filled)
    percentage = f" {int(progress * 100)}% "
    
    try:
        stdscr.addstr(y, 2, bar, color_progress)
        pct_x = (width - len(percentage)) // 2
        stdscr.addstr(y, pct_x, percentage, color_status | curses.A_BOLD)
    except curses.error:
        pass


def draw_status_bar(stdscr, height: int, width: int,
                    index: int, total: int, wpm: int, 
                    paused: bool, color_status) -> None:
    """Draw the bottom status bar."""
    parts = [
        f"Word {index}/{total}",
        f"{wpm} WPM",
    ]
    if paused and index < total:
        parts.append("PAUSED")
    elif index >= total and total > 0:
        parts.append("DONE")
    parts.append("m:Menu  q:Quit")
    
    status = " │ ".join(parts)
    if len(status) > width - 1:
        status = status[:width - 4] + '...'
    
    try:
        stdscr.addstr(height - 1, 0, status.ljust(width), color_status)
    except curses.error:
        pass
