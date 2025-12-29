#!/usr/bin/env python3
"""Simple game run test"""

import sys
import pygame

# Set up pygame and run game briefly
pygame.init()
screen = pygame.display.set_mode((1380, 800))
pygame.display.set_caption("MazeRunner X - Test")

import mazerunner_x
import homescreen

print("Creating menu...")
menu = homescreen.HomeScreen(screen)
print("Menu created successfully!")

# Try to show the mode menu
print("\nTrying to show mode menu...")
try:
    result = menu.mode_menu(screen)
    print(f"Mode menu result: {result}")
except KeyboardInterrupt:
    print("User interrupted")
except Exception as e:
    print(f"Error in mode_menu: {e}")
    import traceback
    traceback.print_exc()

pygame.quit()
print("Test complete!")
