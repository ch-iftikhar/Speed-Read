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
        self._last_chunk = ""
        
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
        self.color_dim = self.colors.get_pair('dark_gray')
        self.color_ghost = self.colors.get_pair('black')  # Extra dim for neighbors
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
        """Draw 3-word layout. CENTER WORD LOCKED, neighbors float around it."""
        y = height // 2 if self.config.center_vertical else height // 3
        
        if not chunk:
            return
        
        words = chunk.split()
        current = words[0] if words else chunk
        gap = "   "
        
        # Get neighbors
        prev_word = ""
        next_word = ""
        if self.config.smooth_transitions:
            chunks = engine.chunks
            idx = engine.index
            if idx > 0:
                pc = chunks[idx - 1]
                prev_word = pc.split()[0] if pc.split() else pc
            if idx < len(chunks) - 1:
                nc = chunks[idx + 1]
                next_word = nc.split()[0] if nc.split() else nc
        
        # Apply scaling
        scale = self.config.text_scale
        if scale > 1.0:
            prev_word = ''.join(c * int(scale) for c in prev_word) if prev_word else ""
            current = ''.join(c * int(scale) for c in current)
            next_word = ''.join(c * int(scale) for c in next_word) if next_word else ""
        
        # ═════════════════════════════════════════
        # CRITICAL: Center of CURRENT word is locked at screen center
        # Neighbors float at fixed offsets from center
        # ═════════════════════════════════════════
        
        center_x = width // 2
        current_half = len(current) // 2
        current_start_x = center_x - current_half  # Current word starts here
        
        # Draw previous word (positioned left of current with gap)
        if prev_word:
            prev_end_x = current_start_x - len(gap)
            prev_start_x = prev_end_x - len(prev_word)
            if prev_end_x > 0:
                if prev_start_x < 0:
                    visible_part = prev_word[-prev_end_x:]
                    try:
                        self.stdscr.addstr(y, 0, visible_part, self.color_ghost)
                    except curses.error:
                        pass
                else:
                    try:
                        self.stdscr.addstr(y, prev_start_x, prev_word, self.color_ghost)
                    except curses.error:
                        pass
        
        # Draw current word (ALWAYS at fixed center position)
        try:
            if self.config.focus_marker and len(current) > 1:
                fix_idx = engine.get_fixation(current)
                # Before focus
                self.stdscr.addstr(y, current_start_x, current[:fix_idx], self.color_word)
                # Focus character
                self.stdscr.addstr(y, current_start_x + fix_idx, current[fix_idx],
                                 self.color_focus | curses.A_BOLD)
                # After focus
                self.stdscr.addstr(y, current_start_x + fix_idx + 1, 
                                 current[fix_idx + 1:], self.color_word)
            else:
                self.stdscr.addstr(y, current_start_x, current, self.color_word)
        except curses.error:
            pass
        
        # Draw next word (positioned right of current with gap)
        if next_word:
            next_start_x = current_start_x + len(current) + len(gap)
            if next_start_x < width:
                visible_chars = width - next_start_x
                visible_part = next_word[:visible_chars]
                try:
                    self.stdscr.addstr(y, next_start_x, visible_part, self.color_ghost)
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
