#!/usr/bin/env python3
"""Fix grid indexing from grid[x][y] to grid[y][x] for rectangular grids"""

with open('mazerunner_x.py', 'r') as f:
    lines = f.readlines()

# Fix specific patterns where grid[x][y] should be grid[y][x]
fixed_lines = []
for i, line in enumerate(lines, 1):
    # Only fix lines that have grid[ access
    if 'self.grid[' in line:
        # This is tricky - we need context-aware replacements
        # Pattern: self.grid[x][y] -> self.grid[y][x]
        # But we need to be careful about indexing order
        
        # Simple pattern match
        if 'self.grid[x][' in line and '][y]' in line:
            line = line.replace('self.grid[x][', 'self.grid[y][').replace('][y]', '][x]')
        elif 'self.grid[y][' in line and '][x]' in line:
            # Already corrected, skip
            pass
        elif 'self.grid[nx][' in line and '][ny]' in line:
            line = line.replace('self.grid[nx][', 'self.grid[ny][').replace('][ny]', '][nx]')
        elif 'self.grid[next_pos[0]][' in line:
            # next_pos[0] is x (col), next_pos[1] is y (row)
            # Should be grid[next_pos[1]][next_pos[0]]
            line = line.replace('self.grid[next_pos[0]][next_pos[1]]', 'self.grid[next_pos[1]][next_pos[0]]')
        elif 'self.grid[pos[0]][' in line:
            # Similar fix for pos
            line = line.replace('self.grid[pos[0]][pos[1]]', 'self.grid[pos[1]][pos[0]]')
    
    fixed_lines.append(line)

with open('mazerunner_x.py', 'w') as f:
    f.writelines(fixed_lines)

print("Grid indexing fixes applied!")
