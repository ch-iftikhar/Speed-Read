"""Curses-based terminal renderer for SpeedRead."""

import curses
import time
from typing import List

from .color_scheme import ColorScheme
from .components import draw_menu, draw_progress_bar, draw_status_bar


class CursesRenderer:
    """Handles all terminal drawing via curses."""
    
    def __init__(self, config):
        self.config = config
        self.stdscr = None
        self.colors = None
        
        # Color attributes (set after init)
        self.color_word = 0
        self.color_focus = 0
        self.color_preview = 0
        self.color_progress = 0
        self.color_status = 0
    
    def init(self, stdscr):
        """Initialize curses screen."""
        self.stdscr = stdscr
        curses.curs_set(0)
        curses.start_color()
        curses.use_default_colors()
        
        self.colors = ColorScheme()
        self.color_word = self.colors.get_pair(self.config.color_word)
        self.color_focus = self.colors.get_pair(self.config.color_focus)
        self.color_preview = self.colors.get_pair(self.config.color_preview)
        self.color_progress = self.colors.get_pair(self.config.color_progress)
        self.color_status = self.colors.get_pair(
            self.config.color_status_fg,
            self.config.color_status_bg
        )
    
    def render(self, engine) -> None:
        """Render a complete frame from engine state."""
        self.stdscr.erase()
        height, width = self.stdscr.getmaxyx()
        
        chunk = engine.get_current_chunk()
        total = len(engine.chunks)
        
        if engine.show_menu:
            draw_menu(self.stdscr, height, width, engine.config.wpm,
                     engine.index, total, engine.config)
        elif chunk:
            self._draw_chunk(chunk, height, width, engine)
            if self.config.show_context_preview:
                self._draw_preview(engine.get_next_chunks(), height, width)
        else:
            self._draw_empty(height, width, engine.index, total)
        
        draw_status_bar(self.stdscr, height, width,
                       engine.index, total, engine.config.wpm,
                       engine.paused, self.color_status)
        
        if self.config.show_progress_bar:
            draw_progress_bar(self.stdscr, height, width,
                            engine.index, total,
                            self.color_progress, self.color_status)
        
        self.stdscr.refresh()
    
    def _draw_chunk(self, chunk: str, height: int, width: int, engine) -> None:
        """Draw the current text chunk with focus highlighting."""
        display_text = chunk
        scale = self.config.text_scale
        
        # Apply text scaling
        if scale > 1.0:
            scaled_words = []
            for word in display_text.split():
                scaled_chars = ''.join(c * int(scale) for c in word)
                scaled_words.append(scaled_chars)
            display_text = ' '.join(scaled_words)
        
        # Center position
        y = height // 2 if self.config.center_vertical else height // 3
        x = max(0, (width - len(display_text)) // 2)
        
        if self.config.focus_marker and display_text:
            first_word = display_text.split()[0] if display_text.split() else display_text
            fixation_idx = engine.get_fixation(first_word)
            abs_fix_x = x + fixation_idx
            
            try:
                self.stdscr.addstr(y, x, display_text[:fixation_idx], self.color_word)
                self.stdscr.addstr(y, abs_fix_x, display_text[fixation_idx],
                                 self.color_focus | curses.A_BOLD)
                self.stdscr.addstr(y, abs_fix_x + 1, display_text[fixation_idx + 1:],
                                 self.color_word)
            except curses.error:
                pass
        else:
            try:
                self.stdscr.addstr(y, x, display_text, self.color_word)
            except curses.error:
                pass
    
    def _draw_preview(self, next_chunks: List[str], height: int, width: int) -> None:
        """Draw preview of upcoming text."""
        y = height // 2 + 2
        preview_text = ' | '.join(next_chunks[:self.config.context_preview_count])
        if len(preview_text) > width - 4:
            preview_text = preview_text[:width - 7] + '...'
        x = max(0, (width - len(preview_text)) // 2)
        try:
            self.stdscr.addstr(y, x, preview_text, self.color_preview)
        except curses.error:
            pass
    
    def _draw_empty(self, height: int, width: int, index: int, total: int) -> None:
        """Draw initial/completion screen."""
        if total == 0:
            msg = "No content to display"
        elif index >= total:
            msg = "Finished! Press Space to restart"
        else:
            msg = "Press Space to begin reading"
        y = height // 2
        x = max(0, (width - len(msg)) // 2)
        try:
            self.stdscr.addstr(y, x, msg, curses.A_BOLD)
        except curses.error:
            pass
