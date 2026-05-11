"""Configuration management for SpeedRead."""

from dataclasses import dataclass
from typing import Optional
import json
import os


@dataclass
class Config:
    """Default configuration for SpeedRead. Override via CLI flags."""
    
    # Display
    display_mode: str = "word"          # word | phrase | sentence | adaptive
    wpm: int = 300                      # Words per minute (initial)
    wpm_min: int = 50                   # Minimum WPM
    wpm_max: int = 1500                 # Maximum WPM
    wpm_step: int = 25                  # WPM increment/decrement step
    
    # Phrase/Sentence mode settings
    words_per_chunk: int = 3            # Fixed words per chunk (phrase mode)
    max_chunk_chars: int = 40           # Max characters per chunk (adaptive mode)
    sentence_delimiter: str = ".!?;:"   # Sentence boundary characters
    
    # Visual
    text_scale: float = 1.0             # Relative text size
    focus_marker: bool = True           # Highlight the optimal fixation point
    focus_position: float = 0.33        # Position of focus marker (0.0-1.0)
    center_vertical: bool = True        # Center text vertically
    show_progress_bar: bool = True      # Show progress bar
    show_context_preview: bool = False  # Show next few words
    smooth_transitions: bool = True          # Show previous word dimmed
    context_preview_count: int = 3      # Number of preview words
    
    # Color scheme
    color_word: str = "white"
    color_focus: str = "yellow"
    color_preview: str = "dark_gray"
    color_progress: str = "cyan"
    color_status_bg: str = "blue"
    color_status_fg: str = "white"
    
    # Behavior
    start_paused: bool = True
    auto_restart: bool = False
    save_progress: bool = True
    progress_file: str = "~/.speedread_progress.json"
    show_wpm_marker: bool = True
    
    # Advanced
    fixation_algorithm: str = "standard"  # standard | left_heavy | center
    preprocess_text: bool = True
    strip_punctuation: bool = False
    double_space_pause: bool = True
    
    # Variable timing
    variable_timing: bool = True         # Enable per-word variable timing
    timing_factor_min: float = 0.6       # Minimum multiplier (short words)
    timing_factor_max: float = 2.0       # Maximum multiplier (long words)
    timing_reference_len: float = 5.0    # Reference word length for scaling
    
    # GUI-specific
    use_gui: bool = False
    font_name: str = "Noto Sans"
    font_size: int = 36
    window_width: int = 800
    window_height: int = 400
    fullscreen: bool = False


def load_config_from_file(filepath: str) -> dict:
    """Load configuration from a JSON file."""
    if os.path.exists(filepath):
        with open(filepath, 'r') as f:
            return json.load(f)
    return {}


def merge_config(config: Config, overrides: dict) -> Config:
    """Merge dictionary overrides into a Config object."""
    for key, value in overrides.items():
        if hasattr(config, key):
            setattr(config, key, value)
    return config
