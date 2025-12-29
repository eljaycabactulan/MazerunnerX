#!/usr/bin/env python3
"""Test script to identify errors in mazerunner_x.py"""

import sys
import traceback

try:
    print("Importing mazerunner_x...")
    import mazerunner_x
    print("Import successful!")
    
    print("Checking constants...")
    print(f"GRID_ROWS: {mazerunner_x.GRID_ROWS}")
    print(f"GRID_COLS: {mazerunner_x.GRID_COLS}")
    print(f"CELL_SIZE: {mazerunner_x.CELL_SIZE}")
    print(f"GAME_BOARD_WIDTH: {mazerunner_x.GAME_BOARD_WIDTH}")
    print(f"INFO_PANEL_WIDTH: {mazerunner_x.INFO_PANEL_WIDTH}")
    print("All constants OK!")
    
except Exception as e:
    print(f"Error: {e}", file=sys.stderr)
    traceback.print_exc()
    sys.exit(1)

print("\nGame module loaded successfully!")
