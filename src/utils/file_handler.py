"""File handling utilities."""
from pathlib import Path
from typing import Optional


def detect_encoding(filepath: str) -> str:
    """Detect file encoding (simplified)."""
    # For now, default to UTF-8
    return 'utf-8'


def read_file(filepath: str) -> str:
    """Read file with automatic encoding detection."""
    path = Path(filepath)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {filepath}")
    
    # Try UTF-8 first, fall back to latin-1
    try:
        return path.read_text(encoding='utf-8')
    except UnicodeDecodeError:
        return path.read_text(encoding='latin-1', errors='replace')
