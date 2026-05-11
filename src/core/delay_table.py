"""Pre-computed delay table with background analysis daemon.

Maps chunk index -> delay in seconds.
Main thread does O(1) lookup; daemon thread pre-computes ahead.
"""

import threading
import time
from typing import Dict, List, Optional


class DelayTable:
    """
    Hash table for word timing delays.
    
    - get(index): O(1) lookup, never blocks
    - Background daemon: pre-computes delays for upcoming chunks
    - Falls back to simple heuristic for uncached indices
    """
    
    def __init__(self, chunks: List[str], config):
        self.chunks = chunks
        self.config = config
        self._table: Dict[int, float] = {}
        self._lock = threading.Lock()
        self._running = False
        self._thread: Optional[threading.Thread] = None
        
        # Pre-compute first batch immediately (no waiting on start)
        self._analyze_range(0, min(100, len(chunks)))
    
    # ═══════════════════════════════════════════
    # PUBLIC API
    # ═══════════════════════════════════════════
    
    def get(self, index: int) -> float:
        """
        Get delay for chunk at index.
        Returns cached value if available, otherwise computes on-the-fly.
        Never blocks — always returns immediately.
        """
        # Fast path: cached
        with self._lock:
            if index in self._table:
                return self._table[index]
        
        # Slow path: compute now and cache for next time
        delay = self._compute_delay(self.chunks[index])
        with self._lock:
            self._table[index] = delay
        return delay
    
    def start(self):
        """Start background analysis daemon."""
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()
    
    def stop(self):
        """Stop background daemon."""
        self._running = False
    
    def invalidate(self):
        """Clear cache (called when WPM changes)."""
        with self._lock:
            self._table.clear()
        # Re-precompute first batch
        self._analyze_range(0, min(100, len(self.chunks)))
    
    @property
    def cache_hit_rate(self) -> float:
        """Percentage of cached lookups (for debugging)."""
        total = len(self.chunks)
        if total == 0:
            return 100.0
        with self._lock:
            return (len(self._table) / total) * 100
    
    # ═══════════════════════════════════════════
    # INTERNAL
    # ═══════════════════════════════════════════
    
    def _loop(self):
        """Background loop: analyze chunks progressively."""
        idx = 100  # Start after pre-computed batch
        
        while self._running and idx < len(self.chunks):
            end = min(idx + 50, len(self.chunks))
            self._analyze_range(idx, end)
            idx = end
            time.sleep(0.005)  # Tiny sleep to avoid CPU hogging
    
    def _analyze_range(self, start: int, end: int):
        """Compute delays for a range of chunks."""
        for i in range(start, end):
            delay = self._compute_delay(self.chunks[i])
            with self._lock:
                self._table[i] = delay
    
    def _compute_delay(self, chunk: str) -> float:
        """
        Compute delay for a single chunk.
        
        Uses sqrt-scaled word length for natural feel:
        - Short words (~3 chars): ~0.77x base delay
        - Average words (~5 chars): 1.0x base delay
        - Long words (~10 chars): ~1.41x base delay
        - Very long (~15 chars): ~1.73x base delay (capped at 2.0x)
        """
        if not chunk:
            return 0.3
        
        base_delay = 60.0 / self.config.wpm
        
        if not self.config.variable_timing:
            return base_delay
        
        # Get first word length
        first_word = chunk.split()[0] if chunk.split() else chunk
        word_len = len(first_word)
        ref = self.config.timing_reference_len
        
        # Sqrt scaling: dampens extremes
        factor = (word_len / ref) ** 0.5
        
        # Clamp to reasonable range
        factor = max(self.config.timing_factor_min,
                     min(self.config.timing_factor_max, factor))
        
        return base_delay * factor
