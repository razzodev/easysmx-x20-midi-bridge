# EasySMX X20 MIDI Bridge for DJing

Transform your EasySMX X20 gaming controller into a professional DJ MIDI controller for djay Pro (or any MIDI-compatible DJ software).

![Controller Preview](https://img.shields.io/badge/Platform-macOS-blue) ![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-green)

## Features

- ✅ **Full Button Mapping** - All buttons (A, B, X, Y, bumpers, D-Pad, etc.) mapped to MIDI
- ✅ **Analog Stick Support** - Left/right sticks and triggers as MIDI CC
- ✅ **M Button Combos** - M1-M4 back buttons send unique MIDI notes
- ✅ **D-Pad as CC Messages** - Compatible with djay Pro tempo/loop controls
- ✅ **Wireless Support** - Works via Bluetooth
- ✅ **OBS Overlay** - Real-time controller visualization for streaming

## Requirements

- macOS (tested on macOS 14+)
- Python 3.9 or higher
- EasySMX X20 controller (wired or wireless)
- DJ software that supports MIDI (djay Pro, Traktor, Serato, etc.)

## Installation

### 1. Clone the Repository

```bash
git clone <your-repo-url>
cd easySMX-x20-midi-bridge
```

### 2. Install Python Dependencies

```bash
pip3 install -r requirements.txt
```

### 3. Create Spotlight Launchers (Optional)

This creates launcher apps you can find in Spotlight (Cmd+Space):

```bash
./create_launchers.sh
```

Now you can:
- Press **Cmd+Space**
- Type "**Start MIDI Bridge**" or "**Start Controller Visualizer**"
- Press Enter to launch

## Usage

### Basic Setup

1. **Connect your controller** (USB or Bluetooth)
2. **Run the MIDI bridge:**
   ```bash
   python3 gamepad_to_midi.py
   ```
3. **Configure your DJ software:**
   - In djay Pro, go to Settings → MIDI
   - Select "IAC Driver Bus 1" as MIDI input
   - Use MIDI Learn to assign buttons

### Controller Mappings

#### Buttons → MIDI Notes

| Button | MIDI Note | Note Name |
|--------|-----------|-----------|
| A | 60 | C4 |
| B | 62 | D4 |
| X | 64 | E4 |
| Y | 65 | F4 |
| LB (Left Bumper) | 80 | G#5 |
| RB (Right Bumper) | 69 | A4 |
| Start | 72 | C5 |
| Back | 71 | B4 |
| L3 (Left Stick Click) | 74 | D5 |
| R3 (Right Stick Click) | 76 | E5 |
| Guide/Home | 77 | F5 |

#### D-Pad → MIDI CC (Control Change)

| D-Pad | CC Number |
|-------|-----------|
| Up | 48 |
| Down | 50 |
| Left | 52 |
| Right | 53 |

**Note:** D-Pad buttons send CC messages (value 127 on press, 0 on release) which work perfectly for djay Pro's Tempo +/-, Loop Half/Double functions.

#### M Button Combos → Unique MIDI Notes

The M1-M4 back buttons are hardware-programmed macros. They send unique MIDI notes without triggering the individual buttons:

| M Button | Combo | MIDI Note | Note Name |
|----------|-------|-----------|-----------|
| M1 | R3 + A | 90 | F#6 |
| M2 | Guide + A | 91 | G6 |
| M3 | R3 + B | 92 | G#6 |
| M4 | Guide + B | 93 | A6 |

#### Analog Controls → MIDI CC

| Control | CC Number | Range |
|---------|-----------|-------|
| Left Stick X | 1 | 0-127 |
| Left Stick Y | 2 | 0-127 |
| Right Stick X | 3 | 0-127 |
| Right Stick Y | 4 | 0-127 |
| Left Trigger (LT) | 5 | 0-127 |
| Right Trigger (RT) | 6 | 0-127 |

### Programming M Buttons

To customize what the M1-M4 buttons send:

1. **Hold C + M1** for 5 seconds (enters programming mode)
2. **Press the button combo** you want (e.g., R3 + A)
3. **Press C + M1 again** to save

Repeat for M2, M3, M4 as needed.

**Clear all programming:** Hold **C button** for 5 seconds

## OBS Streaming Overlay

Show your controller inputs live on stream!

### Running the Visualizer

```bash
python3 controller_visualizer.py
```

Or use Spotlight: **"Start Controller Visualizer"**

### Setting Up in OBS

1. **Add Window Capture** source
2. **Select** "controller_visualizer.py" window
3. **Add Chroma Key filter:**
   - Right-click source → Filters → Add → Chroma Key
   - Key Color Type: Green
   - Similarity: 400
   - Smoothness: 80
4. **Position** the overlay on your stream

The visualizer shows:
- All button presses (highlighted in real-time)
- Joystick positions
- Trigger fill levels
- D-Pad indicators
- M button combo activations

## Configuration

### Customizing MIDI Mappings

Edit `midi_config.json` to change MIDI note/CC assignments:

```json
{
  "midi_settings": {
    "channel": 0,
    "port_name": "IAC Driver Bus 1",
    "velocity": 127
  },
  "button_mappings": {
    "mappings": {
      "0_A_Button": 60,
      "1_B_Button": 62,
      ...
    }
  }
}
```

After editing, restart the MIDI bridge.

## Troubleshooting

### Controller Not Detected

**Wired:**
- Unplug and replug the USB cable
- Check cable connection

**Wireless:**
- Put controller in pairing mode (hold Guide button for 5 seconds)
- macOS Settings → Bluetooth → Pair "EasySMX X20"

### D-Pad Actions Keep Repeating

Make sure you're using **IAC Driver Bus 1** as the MIDI input in djay Pro, not "Bome MIDI Translator". The direct connection is required for proper D-Pad behavior.

### M Buttons Don't Work

1. Make sure they're programmed (see "Programming M Buttons" above)
2. The script detects combos - pressing the individual buttons (R3, Guide, A, B) alone should work normally
3. Only when pressed together do they trigger the M button MIDI notes

### MIDI Bridge Won't Start

```bash
# Check if python3 is installed
python3 --version

# Install dependencies
pip3 install -r requirements.txt

# Run with verbose output
python3 gamepad_to_midi.py
```

## Project Structure

```
easySMX-x20-midi-bridge/
├── gamepad_to_midi.py         # Main MIDI bridge script
├── controller_visualizer.py   # OBS overlay visualizer
├── midi_config.json           # MIDI configuration
├── requirements.txt           # Python dependencies
├── create_launchers.sh        # Create Spotlight launcher apps
└── README.md                  # This file
```

## Technical Details

- **MIDI Protocol:** Sends via macOS IAC Driver (virtual MIDI bus)
- **Button Detection:** pygame joystick API
- **Combo Detection:** Simultaneous button state checking
- **D-Pad Implementation:** CC messages (127/0) for press/release
- **Refresh Rate:** 60 Hz polling rate

## Contributing

Contributions welcome! Feel free to:
- Report bugs
- Suggest features
- Submit pull requests
- Share your MIDI mappings

## License

MIT License - Feel free to use, modify, and distribute!

## Credits

Created for DJs who want to use affordable gaming controllers for professional DJ software.

**Special thanks to:**
- EasySMX for making affordable, quality controllers
- The Python gaming and MIDI communities

---

**Happy DJing! 🎧🎮**
