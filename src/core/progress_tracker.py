"""Reading progress persistence."""

import json
import os
import time
from pathlib import Path
from typing import Optional


class ProgressTracker:
    """Handles saving and loading reading progress."""
    
    def __init__(self, progress_file: str = "~/.speedread_progress.json"):
        self.progress_file = os.path.expanduser(progress_file)
        self.data = self._load()
    
    def _load(self) -> dict:
        """Load progress data from file."""
        if os.path.exists(self.progress_file):
            try:
                with open(self.progress_file, 'r') as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError):
                pass
        return {}
    
    def save(self, filepath: str, index: int, wpm: int):
        """Save progress for a file."""
        key = str(Path(filepath).resolve())
        self.data[key] = {
            'index': index,
            'wpm': wpm,
            'timestamp': time.time(),
            'filename': Path(filepath).name
        }
        try:
            os.makedirs(os.path.dirname(self.progress_file), exist_ok=True)
            with open(self.progress_file, 'w') as f:
                json.dump(self.data, f, indent=2)
        except IOError:
            pass
    
    def get_progress(self, filepath: str) -> Optional[dict]:
        """Get saved progress for a file."""
        key = str(Path(filepath).resolve())
        return self.data.get(key)
    
    def clear_progress(self, filepath: str = None):
        """Clear progress for a specific file or all files."""
        if filepath:
            key = str(Path(filepath).resolve())
            self.data.pop(key, None)
        else:
            self.data = {}
        self._save_all()
    
    def _save_all(self):
        """Save all progress data."""
        try:
            os.makedirs(os.path.dirname(self.progress_file), exist_ok=True)
            with open(self.progress_file, 'w') as f:
                json.dump(self.data, f, indent=2)
        except IOError:
            pass
