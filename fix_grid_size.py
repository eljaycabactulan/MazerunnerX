#!/usr/bin/env python3
"""Script to replace GRID_SIZE with GRID_ROWS and GRID_COLS"""

import re

with open('mazerunner_x.py', 'r') as f:
    content = f.read()

# Pattern mapping for replacements
# X (column) operations
replacements = [
    # Y coordinate bounds (use GRID_ROWS)
    (r'for i in range\(GRID_SIZE\)', 'for i in range(GRID_ROWS)'),
    (r'for j in range\(GRID_SIZE\)', 'for j in range(GRID_COLS)'),
    (r'y < GRID_SIZE - 2', 'y < GRID_ROWS - 2'),
    (r'x < GRID_SIZE - 2', 'x < GRID_COLS - 2'),
    (r'y > 1 and \(x, y - 2\)', 'y > 1 and (x, y - 2)'),  # No change needed, context dependent
    # Y bounds in conditionals - row checking
    (r'0 <= y - 1 < GRID_SIZE', '0 <= y - 1 < GRID_ROWS'),
    (r'0 <= y \+ 1 < GRID_SIZE', '0 <= y + 1 < GRID_ROWS'),
    (r'0 <= y < GRID_SIZE', '0 <= y < GRID_ROWS'),
    # X bounds in conditionals - column checking
    (r'0 <= x < GRID_SIZE and', '0 <= x < GRID_COLS and'),
    (r'0 <= x - 1 < GRID_SIZE', '0 <= x - 1 < GRID_COLS'),
    (r'0 <= x \+ 1 < GRID_SIZE', '0 <= x + 1 < GRID_COLS'),
    # Section bias y ranges  
    (r'target_y_min = GRID_SIZE \* 2 // 3', 'target_y_min = GRID_ROWS * 2 // 3'),
    (r'target_y_max = GRID_SIZE - 2', 'target_y_max = GRID_ROWS - 2'),
    (r'target_y_min = GRID_SIZE // 3', 'target_y_min = GRID_ROWS // 3'),
    (r'target_y_max = GRID_SIZE \* 2 // 3', 'target_y_max = GRID_ROWS * 2 // 3'),
    (r'target_y_max = GRID_SIZE // 3', 'target_y_max = GRID_ROWS // 3'),
    # Min path separation
    (r'GRID_SIZE // 8', 'GRID_ROWS // 8'),
    # General boundary checks - multiple GRID_SIZE
    (r'not \(0 <= next_pos\[0\] < GRID_SIZE and 0 <= next_pos\[1\] < GRID_SIZE', 
     'not (0 <= next_pos[0] < GRID_COLS and 0 <= next_pos[1] < GRID_ROWS'),
    (r'0 <= pos\[0\] < GRID_SIZE and 0 <= pos\[1\] < GRID_SIZE',
     '0 <= pos[0] < GRID_COLS and 0 <= pos[1] < GRID_ROWS'),
]

# Apply replacements
for old, new in replacements:
    content = re.sub(old, new, content)

# Additional manual fixes for complex patterns
# Fix remaining generic GRID_SIZE that appear in bounds checks
content = re.sub(r'y < GRID_SIZE', 'y < GRID_ROWS', content)
content = re.sub(r'x < GRID_SIZE', 'x < GRID_COLS', content)
content = re.sub(r'nx < GRID_SIZE', 'nx < GRID_COLS', content)
content = re.sub(r'ny < GRID_SIZE', 'ny < GRID_ROWS', content)

# Write back
with open('mazerunner_x.py', 'w') as f:
    f.write(content)

print("Replacements complete!")
