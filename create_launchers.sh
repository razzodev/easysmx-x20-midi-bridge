#!/bin/bash
# Create macOS .app launchers for Spotlight search
# These apps will launch the MIDI bridge and visualizer

set -e

# Get the directory where this script lives (the repo root)
REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APPS_DIR="/Applications/EasySMX MIDI Bridge"

echo "======================================================================"
echo "  Creating EasySMX X20 MIDI Bridge Launchers"
echo "======================================================================"
echo ""
echo "Repository: $REPO_DIR"
echo "Apps will be installed to: $APPS_DIR"
echo ""

# Create Applications directory
mkdir -p "$APPS_DIR"

# Create temporary AppleScript for Start MIDI Bridge
cat > /tmp/start_midi.applescript << EOF
tell application "Terminal"
	activate
	do script "python3 '$REPO_DIR/gamepad_to_midi.py'; echo ''; echo 'Bridge stopped. Close this window.'"
end tell
EOF

# Create temporary AppleScript for Start Controller Visualizer
cat > /tmp/start_viz.applescript << EOF
tell application "Terminal"
	activate
	do script "python3 '$REPO_DIR/controller_visualizer.py'; echo ''; echo 'Visualizer stopped. Close this window.'"
end tell
EOF

# Compile to .app bundles
echo "Creating: Start MIDI Bridge.app"
osacompile -o "$APPS_DIR/Start MIDI Bridge.app" /tmp/start_midi.applescript

echo "Creating: Start Controller Visualizer.app"
osacompile -o "$APPS_DIR/Start Controller Visualizer.app" /tmp/start_viz.applescript

# Clean up temp files
rm -f /tmp/start_midi.applescript /tmp/start_viz.applescript

echo ""
echo "======================================================================"
echo "  ✓ Installation Complete!"
echo "======================================================================"
echo ""
echo "Launcher apps created in:"
echo "  $APPS_DIR"
echo ""
echo "Available apps:"
echo "  • Start MIDI Bridge.app"
echo "  • Start Controller Visualizer.app"
echo ""
echo "How to use:"
echo "  1. Press Cmd+Space (Spotlight)"
echo "  2. Type 'Start MIDI Bridge' or 'Start Controller Visualizer'"
echo "  3. Press Enter"
echo ""
echo "Note: The first time you run these, macOS may ask for Terminal permissions."
echo "======================================================================"
