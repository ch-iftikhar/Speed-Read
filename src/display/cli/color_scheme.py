"""Color management for curses display."""
import curses


class ColorScheme:
    """Maps color names to curses color pairs."""
    
    COLOR_MAP = {
        'black': curses.COLOR_BLACK,
        'red': curses.COLOR_RED,
        'green': curses.COLOR_GREEN,
        'yellow': curses.COLOR_YELLOW,
        'blue': curses.COLOR_BLUE,
        'magenta': curses.COLOR_MAGENTA,
        'cyan': curses.COLOR_CYAN,
        'white': curses.COLOR_WHITE,
        'dark_gray': 8,
        'light_gray': 7,
    }
    
    def __init__(self):
        self.pairs = {}
        self._next_pair = 1
    
    def get_pair(self, fg: str, bg: str = 'black') -> int:
        """Get or create a color pair."""
        key = (fg, bg)
        if key not in self.pairs:
            fg_color = self.COLOR_MAP.get(fg, curses.COLOR_WHITE)
            bg_color = self.COLOR_MAP.get(bg, curses.COLOR_BLACK)
            curses.init_pair(self._next_pair, fg_color, bg_color)
            self.pairs[key] = curses.color_pair(self._next_pair)
            self._next_pair += 1
        return self.pairs[key]
