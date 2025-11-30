# Building MazeRunnerX Executable

## Quick Start (Windows)

1. **Install PyInstaller:**
   ```bash
   pip install pyinstaller
   ```

2. **Build the executable:**
   - **Option A:** Double-click `build_exe.bat`
   - **Option B:** Run manually:
     ```bash
     pyinstaller --onefile --windowed --name "MazeRunnerX" --add-data "assets;assets" --hidden-import=pygame mazerunner_x.py
     ```

3. **Find your executable:**
   - The `.exe` file will be in the `dist/` folder
   - File name: `MazeRunnerX.exe`

## Using the Spec File (Advanced)

For more control, use the provided spec file:

```bash
pyinstaller MazeRunnerX.spec
```

## Requirements

- Python 3.7+
- pygame (install with: `pip install -r requirements.txt`)
- PyInstaller (install with: `pip install pyinstaller`)

## Troubleshooting

### Missing assets error
If the game can't find assets, make sure the `--add-data "assets;assets"` flag is included (Windows uses `;`, Linux/Mac uses `:`).

### Large file size
The executable includes Python and pygame, so it will be large (50-100MB). This is normal.

### Antivirus warnings
Some antivirus software may flag PyInstaller executables as suspicious. This is a false positive. You can:
- Add an exception for the file
- Use `--codesign` if you have a code signing certificate

## Distribution

To share your game:
1. Copy `MazeRunnerX.exe` from the `dist/` folder
2. Users can run it directly - no Python installation needed!

