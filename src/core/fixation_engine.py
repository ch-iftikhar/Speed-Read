"""Optimal eye fixation point calculation."""


class FixationEngine:
    """Calculates optimal eye fixation points within words."""
    
    @staticmethod
    def find_fixation(word: str, algorithm: str = "standard", ratio: float = 0.33) -> int:
        """
        Find the optimal fixation character index.
        
        The human eye recognizes words most efficiently when fixating
        slightly left of center (around 1/3 into the word).
        
        Args:
            word: The word to analyze
            algorithm: "standard", "left_heavy", or "center"
            ratio: Fixation ratio for standard algorithm (default: 0.33)
        
        Returns:
            Index of optimal fixation point
        """
        if not word or len(word) <= 3:
            return 0
        
        if algorithm == "left_heavy":
            return 0
        elif algorithm == "center":
            return len(word) // 2
        else:  # standard
            return max(0, min(len(word) - 1, int(len(word) * ratio)))
