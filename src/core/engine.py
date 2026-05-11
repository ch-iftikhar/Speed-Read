"""Main speed reading engine - platform-agnostic core loop."""

import time
from pathlib import Path
from typing import List, Optional, Callable

from .config import Config
from .text_processor import process_text
from .fixation_engine import FixationEngine
from .progress_tracker import ProgressTracker


class SpeedReadEngine:
    """
    Core speed reading engine.
    Handles all logic but delegates rendering to a display backend.
    """
    
    def __init__(self, filepath: str, config: Config):
        self.filepath = Path(filepath).resolve()
        self.config = config
        self.tracker = ProgressTracker(config.progress_file)
        
        # Load text
        if not self.filepath.exists():
            raise FileNotFoundError(f"File '{filepath}' not found.")
        
        self.raw_text = self.filepath.read_text(encoding='utf-8', errors='replace')
        self.chunks = process_text(self.raw_text, config.display_mode, config)
        
        # Pre-computed delay table with background analysis daemon
        from .delay_table import DelayTable
        self.delay_table = DelayTable(self.chunks, config)
        self.delay_table.start()
        
        # Restore progress
        saved = self.tracker.get_progress(str(self.filepath))
        if saved and config.save_progress:
            self.index = min(saved['index'], max(0, len(self.chunks) - 1))
            self.config.wpm = saved.get('wpm', config.wpm)
        else:
            self.index = 0
        
        self.paused = config.start_paused
        self.running = True
        self.show_menu = False
        
        # Timing
        self.last_advance = time.time()
        self.pause_until = 0
        
        # Display modes
        self.display_modes = ['word', 'phrase', 'sentence', 'adaptive']
        self.mode_index = self.display_modes.index(config.display_mode) \
            if config.display_mode in self.display_modes else 0
        
        # Callbacks for rendering (set by display backend)
        self.on_render: Optional[Callable] = None
        self.on_quit: Optional[Callable] = None
    
    @property
    def delay(self) -> float:
        """Get delay from pre-computed table. O(1), never blocks."""
        if self.config.wpm <= 0:
            return 1.0
        if not self.chunks or self.index >= len(self.chunks):
            return 60.0 / self.config.wpm
        return self.delay_table.get(self.index)
    
    @property
    def progress_pct(self) -> float:
        """Progress as percentage."""
        return (self.index / len(self.chunks)) * 100 if self.chunks else 0
    
    def get_current_chunk(self) -> str:
        """Get the current text chunk."""
        if 0 <= self.index < len(self.chunks):
            return self.chunks[self.index]
        return ""
    
    def get_next_chunks(self, count: int = 3) -> List[str]:
        """Get upcoming chunks for preview."""
        start = self.index + 1
        end = min(self.index + 1 + count, len(self.chunks))
        return self.chunks[start:end]
    
    def get_fixation(self, word: str) -> int:
        """Get fixation point for a word."""
        return FixationEngine.find_fixation(
            word,
            self.config.fixation_algorithm,
            self.config.focus_position
        )
    
    def _should_pause_for_boundary(self, chunk: str) -> bool:
        """Extra pause at sentence boundaries."""
        if not self.config.double_space_pause or not chunk:
            return False
        return chunk.strip()[-1] in self.config.sentence_delimiter
    
    def cycle_mode(self):
        """Switch to next display mode."""
        self.mode_index = (self.mode_index + 1) % len(self.display_modes)
        self.config.display_mode = self.display_modes[self.mode_index]
        self._reprocess_text()
    
    def _reprocess_text(self):
        """Reprocess text when display mode changes."""
        current_chunk = self.get_current_chunk()
        self.chunks = process_text(self.raw_text, self.config.display_mode, self.config)
        if current_chunk and current_chunk in self.chunks:
            self.index = self.chunks.index(current_chunk)
        else:
            progress = self.index / max(1, len(self.chunks))
            self.index = min(int(progress * len(self.chunks)), len(self.chunks) - 1)
    
    def handle_command(self, command: str) -> bool:
        """
        Process a command from the display backend.
        Returns True if engine should continue running.
        """
        cmd = command.lower()
        
        if cmd in ('quit', 'q', 'escape'):
            self._save_progress()
            self.running = False
            return False
        
        elif cmd == 'space':
            self.index = 0
            self.paused = False
            self.last_advance = time.time()
        
        elif cmd == 'pause':
            self.paused = not self.paused
            if not self.paused:
                self.last_advance = time.time()
        
        elif cmd == 'menu':
            self.show_menu = not self.show_menu
        
        elif cmd == 'jump_back':
            self.index = max(0, self.index - 10)
            self.last_advance = time.time()
        
        elif cmd == 'jump_forward':
            self.index = min(len(self.chunks) - 1, self.index + 10)
            self.last_advance = time.time()
        
        elif cmd == 'step_back':
            self.index = max(0, self.index - 1)
            self.last_advance = time.time()
        
        elif cmd == 'step_forward':
            self.index = min(len(self.chunks) - 1, self.index + 1)
            self.last_advance = time.time()
        
        elif cmd == 'go_start':
            self.index = 0
            self.last_advance = time.time()
        
        elif cmd == 'go_end':
            self.index = max(0, len(self.chunks) - 1)
            self.last_advance = time.time()
        
        elif cmd == 'speed_up':
            self.config.wpm = min(self.config.wpm_max, 
                                  self.config.wpm + self.config.wpm_step)
            if hasattr(self, 'delay_table'):
                self.delay_table.invalidate()
        
        elif cmd == 'speed_down':
            self.config.wpm = max(self.config.wpm_min, 
                                  self.config.wpm - self.config.wpm_step)
            if hasattr(self, 'delay_table'):
                self.delay_table.invalidate()
        
        elif cmd == 'cycle_mode':
            self.cycle_mode()
        
        elif cmd == 'toggle_context':
            self.config.show_context_preview = not self.config.show_context_preview
        
        elif cmd.startswith('preset_'):
            try:
                preset = int(cmd.split('_')[1])
                self.config.wpm = 200 + preset * 100
                if hasattr(self, 'delay_table'):
                    self.delay_table.invalidate()
            except (IndexError, ValueError):
                pass
        
        return True
    
    def tick(self, current_time: float):
        """Advance the engine by one frame."""
        if (not self.paused and 
            not self.show_menu and 
            current_time >= self.pause_until and
            current_time - self.last_advance >= self.delay):
            
            # Cache current delay before advancing index
            current_delay = self.delay
            
            if self.index < len(self.chunks) - 1:
                chunk = self.get_current_chunk()
                if self._should_pause_for_boundary(chunk):
                    self.pause_until = current_time + (current_delay * 1.5)
                self.index += 1
                self.last_advance = current_time
            elif self.index >= len(self.chunks) - 1:
                self.index = len(self.chunks)
                if self.config.auto_restart:
                    self.index = 0
                else:
                    self.paused = True
    
    def _save_progress(self):
        """Save current progress."""
        if hasattr(self, 'delay_table'):
            self.delay_table.stop()
        if self.config.save_progress and self.index > 0:
            self.tracker.save(str(self.filepath), self.index, self.config.wpm)
