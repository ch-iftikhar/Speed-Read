"""Main entry point for SpeedRead."""

import sys
import time
import argparse
import textwrap
import curses

from core.config import Config, load_config_from_file, merge_config
from core.engine import SpeedReadEngine
from display.cli import CursesRenderer


def parse_args():
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="SPEEDREAD - Scientific Terminal Speed Reader",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=textwrap.dedent("""
        Examples:
          speedread book.txt
          speedread article.txt --wpm 400 --mode phrase
          speedread book.txt --mode adaptive --context
          speedread book.txt --gui  # (requires Tkinter)
        """),
    )
    
    parser.add_argument('file', help='Plain text file to read')
    parser.add_argument('--mode', '-m',
                       choices=['word', 'phrase', 'sentence', 'adaptive'],
                       help='Display mode')
    parser.add_argument('--wpm', '-w', type=int, help='Words per minute')
    parser.add_argument('--scale', '-s', type=float, help='Text scale multiplier')
    parser.add_argument('--context', action='store_true',
                       help='Show context preview')
    parser.add_argument('--no-pause', action='store_true',
                       help='Start immediately')
    parser.add_argument('--no-save', action='store_true',
                       help='Don\'t save progress')
    parser.add_argument('--config', '-c', help='JSON config file')
    parser.add_argument('--gui', action='store_true',
                       help='Use GUI (Tkinter) mode')
    parser.add_argument('--fullscreen', action='store_true',
                       help='Fullscreen mode (GUI only)')
    parser.add_argument('--fixed-timing', action='store_true',
                       help='Use fixed timing (disable variable word timing)')
    parser.add_argument('--no-smooth', action='store_true',
                       help='Disable smooth word transitions')
    
    return parser.parse_args()


def run_cli(filepath: str, config: Config):
    """Run the CLI (curses) version."""
    engine = SpeedReadEngine(filepath, config)
    renderer = CursesRenderer(config)
    
    def main_loop(stdscr):
        renderer.init(stdscr)
        stdscr.nodelay(True)
        stdscr.timeout(16)  # ~60 FPS
        
        while engine.running:
            key = stdscr.getch()
            
            # Map curses keys to commands
            if key != -1:
                command = None
                if key == ord('q') or key == 27:
                    command = 'quit'
                elif key == ord(' '):
                    command = 'space'
                elif key == ord('p'):
                    command = 'pause'
                elif key == ord('m'):
                    command = 'menu'
                elif key == ord('b'):
                    command = 'jump_back'
                elif key == ord('f'):
                    command = 'jump_forward'
                elif key == ord('h'):
                    command = 'step_back'
                elif key == ord('l'):
                    command = 'step_forward'
                elif key == ord('g'):
                    command = 'go_start'
                elif key == ord('G'):
                    command = 'go_end'
                elif key == ord('c'):
                    command = 'toggle_context'
                elif key == ord('v'):
                    command = 'cycle_mode'
                elif key in (curses.KEY_UP, curses.KEY_RIGHT):
                    command = 'speed_up'
                elif key in (curses.KEY_DOWN, curses.KEY_LEFT):
                    command = 'speed_down'
                elif ord('0') <= key <= ord('9'):
                    command = f'preset_{key - ord("0")}'
                
                if command:
                    if not engine.handle_command(command):
                        break
            
            engine.tick(time.time())
            renderer.render(engine)
    
    try:
        curses.wrapper(main_loop)
    except KeyboardInterrupt:
        engine._save_progress()
        print(f"\nProgress saved: {engine.index}/{len(engine.chunks)} chunks "
              f"at {engine.config.wpm} WPM")


def run_gui(filepath: str, config: Config):
    """Run the GUI (Tkinter) version."""
    print("GUI mode not yet implemented. Using CLI fallback.")
    print("This is where we'll plug in the Tkinter renderer for Bangla support.")
    run_cli(filepath, config)


def main():
    args = parse_args()
    
    # Build configuration
    config = Config()
    
    # Load config file if specified
    if args.config:
        config_data = load_config_from_file(args.config)
        config = merge_config(config, config_data)
    
    # Override with CLI arguments (only non-None values)
    cli_overrides = {k: v for k, v in vars(args).items() 
                     if v is not None and k not in ('file', 'config', 'gui')}
    config = merge_config(config, cli_overrides)
    
    # Handle --no-pause flag
    if args.no_pause:
        config.start_paused = False
    
    # Handle --no-save flag
    if args.no_save:
        config.save_progress = False
    
    # Handle --fixed-timing flag
    if args.fixed_timing:
        config.variable_timing = False
    
    # Handle --no-smooth flag
    if args.no_smooth:
        config.smooth_transitions = False
    
    if args.gui:
        config.use_gui = True
    
    # Run appropriate backend
    if config.use_gui:
        run_gui(args.file, config)
    else:
        run_cli(args.file, config)


if __name__ == '__main__':
    main()
