#!/usr/bin/env python3
"""Fix remaining GRID_SIZE references"""

with open('mazerunner_x.py', 'r') as f:
    content = f.read()

# Simply replace all remaining GRID_SIZE with GRID_ROWS for now (since most are used as limits)
# This is a last-resort approach
original_count = content.count('GRID_SIZE')
print(f"Found {original_count} GRID_SIZE references")

# Replace with appropriate context
content = content.replace('GRID_SIZE - 2', 'GRID_ROWS - 2')
content = content.replace('GRID_SIZE-4', 'GRID_ROWS-4')
content = content.replace('GRID_SIZE // ', 'GRID_ROWS // ')
content = content.replace('GRID_SIZE * ', 'GRID_ROWS * ')
content = content.replace('range(GRID_SIZE)', 'range(GRID_ROWS)')
content = content.replace('< GRID_SIZE', '< GRID_ROWS')
content = content.replace('> GRID_SIZE', '> GRID_ROWS')

after_count = content.count('GRID_SIZE')
print(f"Remaining GRID_SIZE references: {after_count}")

with open('mazerunner_x.py', 'w') as f:
    f.write(content)

print("Done!")
