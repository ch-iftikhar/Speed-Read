"""Text normalization utilities."""
import re


def normalize_text(text: str) -> str:
    """Normalize whitespace and line breaks."""
    # Replace multiple newlines with single
    text = re.sub(r'\n{3,}', '\n\n', text)
    # Replace tabs with spaces
    text = text.replace('\t', ' ')
    # Collapse multiple spaces
    text = re.sub(r' +', ' ', text)
    return text.strip()


def strip_html(text: str) -> str:
    """Remove HTML tags from text."""
    return re.sub(r'<[^>]+>', '', text)
