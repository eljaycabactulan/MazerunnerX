#!/usr/bin/env python3
"""Comprehensive fix for grid indexing - swap all self.grid[x][y] to self.grid[y][x]"""

import re

with open('mazerunner_x.py', 'r') as f:
    content = f.read()

# Pattern 1: self.grid[x][y] -> self.grid[y][x]
# Be very careful to match exactly
content = re.sub(r'self\.grid\[x\]\[y\]', 'self.grid[y][x]', content)
content = re.sub(r'self\.grid\[x - 1\]\[y\]', 'self.grid[y][x - 1]', content)
content = re.sub(r'self\.grid\[x \+ 1\]\[y\]', 'self.grid[y][x + 1]', content)
content = re.sub(r'self\.grid\[x - 2\]\[y\]', 'self.grid[y][x - 2]', content)
content = re.sub(r'self\.grid\[x \+ 2\]\[y\]', 'self.grid[y][x + 2]', content)
content = re.sub(r'self\.grid\[x\]\[y - 1\]', 'self.grid[y - 1][x]', content)
content = re.sub(r'self\.grid\[x\]\[y \+ 1\]', 'self.grid[y + 1][x]', content)
content = re.sub(r'self\.grid\[x\]\[y - 2\]', 'self.grid[y - 2][x]', content)
content = re.sub(r'self\.grid\[x\]\[y \+ 2\]', 'self.grid[y + 2][x]', content)

# Pattern 2: self.grid[i][j] (in loops) - i is row, j is col, so keep as is
# Pattern 3: self.grid[pos[0]][pos[1]] - pos[0] is row, pos[1] is col for position tuples
content = re.sub(r'self\.grid\[pos\[0\]\]\[pos\[1\]\]', 'self.grid[pos[0]][pos[1]]', content)

# Pattern 4: self.grid[nextX][nextY] -> self.grid[nextY][nextX] (when nextX/nextY are swapped from x/y)
# This is already done above with the x/y patterns

with open('mazerunner_x.py', 'w') as f:
    f.write(content)

print("Grid indexing fixed!")
