#!/usr/bin/env python3
"""Debug script to test game initialization"""

import sys
import traceback

try:
    print("Step 1: Importing pygame...")
    import pygame
    pygame.init()
    print("✓ Pygame initialized")
    
    print("\nStep 2: Importing mazerunner_x...")
    import mazerunner_x
    print("✓ mazerunner_x imported")
    
    print("\nStep 3: Creating game instance...")
    game = mazerunner_x.MazeRunner(mazerunner_x.GameMode.EXPLORE, None)
    print("✓ Game instance created")
    
    print("\nStep 4: Checking grid dimensions...")
    print(f"  Grid shape: {len(game.grid)} x {len(game.grid[0]) if game.grid else 0}")
    print(f"  Grid rows: {mazerunner_x.GRID_ROWS}, cols: {mazerunner_x.GRID_COLS}")
    print(f"  Player pos: {game.player_pos}")
    print(f"  Goal pos: {game.goal}")
    
    print("\nAll checks passed!")
    
except Exception as e:
    print(f"\n✗ Error occurred: {e}")
    traceback.print_exc()
    sys.exit(1)
