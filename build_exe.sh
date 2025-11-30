#!/bin/bash
echo "Installing PyInstaller..."
pip install pyinstaller

echo ""
echo "Building executable..."
pyinstaller --onefile --windowed --name "MazeRunnerX" --icon=NONE --add-data "assets:assets" --hidden-import=pygame mazerunner_x.py

echo ""
echo "Build complete! Check the 'dist' folder for MazeRunnerX.exe"

