"""Core engine module for SpeedRead."""
from .engine import SpeedReadEngine
from .config import Config, load_config_from_file, merge_config
from .text_processor import TextProcessor, process_text
from .fixation_engine import FixationEngine
from .progress_tracker import ProgressTracker
from .delay_table import DelayTable

__all__ = [
    'SpeedReadEngine',
    'Config',
    'load_config_from_file',
    'merge_config',
    'TextProcessor',
    'process_text',
    'FixationEngine',
    'ProgressTracker',
    'DelayTable',
]
