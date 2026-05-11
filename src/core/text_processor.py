"""Text chunking strategies for different display modes."""

import re
from typing import List


class TextProcessor:
    """Handles text chunking strategies."""
    
    @staticmethod
    def chunk_words(text: str, strip_punc: bool = False, preprocess: bool = True) -> List[str]:
        """Split text into individual words."""
        words = text.split()
        if preprocess:
            if strip_punc:
                words = [w.strip('.,;:!?"\'()[]{}') for w in words if w.strip()]
        return words
    
    @staticmethod
    def chunk_phrases(text: str, words_per_chunk: int = 3, **kwargs) -> List[str]:
        """Split text into fixed-size word groups."""
        words = TextProcessor.chunk_words(text, **kwargs)
        chunks = []
        for i in range(0, len(words), words_per_chunk):
            chunk = ' '.join(words[i:i + words_per_chunk])
            chunks.append(chunk)
        return chunks
    
    @staticmethod
    def chunk_sentences(text: str, delimiter: str = ".!?;:", 
                        max_chars: int = 40, words_per_chunk: int = 3, **kwargs) -> List[str]:
        """Split text into natural sentence chunks."""
        pattern = f'([^{re.escape(delimiter)}]*[{re.escape(delimiter)}]*)'
        raw_chunks = re.findall(pattern, text)
        chunks = []
        for chunk in raw_chunks:
            chunk = chunk.strip()
            if chunk:
                words = chunk.split()
                if len(words) > max_chars // 5:
                    for i in range(0, len(words), words_per_chunk):
                        subchunk = ' '.join(words[i:i + words_per_chunk])
                        chunks.append(subchunk)
                else:
                    chunks.append(chunk)
        return chunks if chunks else TextProcessor.chunk_words(text, **kwargs)
    
    @staticmethod
    def chunk_adaptive(text: str, max_chars: int = 40, **kwargs) -> List[str]:
        """Dynamically chunk based on word length."""
        words = TextProcessor.chunk_words(text, **kwargs)
        chunks = []
        current_chunk = []
        current_len = 0
        
        for word in words:
            word_len = len(word)
            if current_len + word_len + 1 > max_chars and current_chunk:
                chunks.append(' '.join(current_chunk))
                current_chunk = [word]
                current_len = word_len
            else:
                current_chunk.append(word)
                current_len += word_len + (1 if current_chunk else 0)
        
        if current_chunk:
            chunks.append(' '.join(current_chunk))
        
        return chunks if chunks else words
    

def process_text(text: str, mode: str = "word", config=None) -> List[str]:
    """Main entry point: process text based on mode."""
    base = {"strip_punc": config.strip_punctuation, "preprocess": config.preprocess_text} if config else {}
    
    if mode == "word":
        return TextProcessor.chunk_words(text, **base)
    elif mode == "phrase":
        return TextProcessor.chunk_phrases(text, words_per_chunk=config.words_per_chunk, **base)
    elif mode == "sentence":
        return TextProcessor.chunk_sentences(text, delimiter=config.sentence_delimiter,
                                              max_chars=config.max_chunk_chars,
                                              words_per_chunk=config.words_per_chunk, **base)
    elif mode == "adaptive":
        return TextProcessor.chunk_adaptive(text, max_chars=config.max_chunk_chars, **base)
    else:
        return TextProcessor.chunk_words(text, **base)