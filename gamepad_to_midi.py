#!/usr/bin/env python3
"""
EasySMX X20 Controller to MIDI Bridge
Reads gamepad input and sends MIDI messages to Bome MIDI Translator Pro
"""

import pygame
import mido
import time
import sys
import json
import os

# Note names for better readability
NOTE_NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']

def note_number_to_name(note_num):
    """Convert MIDI note number to name (e.g., 60 -> 'C4')"""
    octave = (note_num // 12) - 1
    note = NOTE_NAMES[note_num % 12]
    return f"{note}{octave}"

def load_config():
    """Load MIDI configuration from JSON file"""
    config_path = os.path.join(os.path.dirname(__file__), 'midi_config.json')

    try:
        with open(config_path, 'r') as f:
            config = json.load(f)
        print(f"✓ Loaded configuration from: {config_path}")
        return config
    except FileNotFoundError:
        print(f"WARNING: Config file not found at {config_path}")
        print("Using default configuration")
        return None
    except json.JSONDecodeError as e:
        print(f"ERROR: Invalid JSON in config file: {e}")
        print("Using default configuration")
        return None

# Load configuration or use defaults
CONFIG = load_config()

if CONFIG:
    MIDI_CHANNEL = CONFIG['midi_settings']['channel']
    MIDI_PORT_NAME = CONFIG['midi_settings']['port_name']

    # Parse button mappings - extract just the button ID and note number
    BUTTON_NOTES = {}
    for key, note in CONFIG['button_mappings']['mappings'].items():
        button_id = int(key.split('_')[0])
        BUTTON_NOTES[button_id] = note

    # Use analog mappings from config
    CC_MAPPING = CONFIG['analog_mappings']['mappings']
else:
    # Fallback defaults
    MIDI_CHANNEL = 0
    MIDI_PORT_NAME = "Bome MIDI Translator 1"

    BUTTON_NOTES = {
        0: 60, 1: 62, 2: 64, 3: 65, 4: 80, 5: 69, 6: 71, 7: 72,
        8: 74, 9: 76, 10: 77, 11: 48, 12: 50, 13: 52, 14: 53
    }

    CC_MAPPING = {
        'left_stick_x': 1, 'left_stick_y': 2, 'right_stick_x': 3,
        'right_stick_y': 4, 'left_trigger': 5, 'right_trigger': 6
    }

class GamepadToMIDI:
    def __init__(self):
        """Initialize pygame and MIDI output"""
        print("Initializing Gamepad to MIDI Bridge...")

        # Initialize pygame
        pygame.init()
        pygame.joystick.init()

        # Check for connected controllers
        if pygame.joystick.get_count() == 0:
            print("ERROR: No gamepad detected!")
            print("Please connect your controller and try again.")
            sys.exit(1)

        # Initialize the first gamepad
        self.gamepad = pygame.joystick.Joystick(0)
        self.gamepad.init()
        print(f"✓ Connected to: {self.gamepad.get_name()}")
        print(f"  Buttons: {self.gamepad.get_numbuttons()}")
        print(f"  Axes: {self.gamepad.get_numaxes()}")
        print(f"  Hats: {self.gamepad.get_numhats()}")

        # Initialize MIDI output
        self.setup_midi()

        # Track button states to send Note Off messages
        self.button_states = {}

        # Track previous analog values to reduce MIDI spam
        self.prev_analog = {}

        # D-Pad buttons: send CC messages with 127 on press, 0 on release
        # Button IDs: 11=Up, 12=Down, 13=Left, 14=Right
        # This allows djay Pro to stop when button is released
        self.press_only_buttons = set()  # Not using press-only anymore

        # D-Pad buttons send CC messages (like nanoKontrol2)
        self.cc_buttons = {11, 12, 13, 14}

        # Button combo detection for M1-M4 macro buttons
        # Based on actual controller programming:
        # M1 = R3+A, M2 = Guide+A, M3 = R3+B, M4 = Guide+B
        self.combo_definitions = {
            'M1': frozenset([9, 0]),   # R3 + A
            'M2': frozenset([10, 0]),  # Guide + A
            'M3': frozenset([9, 1]),   # R3 + B
            'M4': frozenset([10, 1]),  # Guide + B
        }

        # MIDI notes for M button combos (using high notes to avoid conflicts)
        self.combo_notes = {
            'M1': 90,  # F#6
            'M2': 91,  # G6
            'M3': 92,  # G#6
            'M4': 93,  # A6
        }

        # Track which combos are currently active
        self.active_combos = set()

        # Track which individual buttons have been "consumed" by combos
        self.combo_consumed_buttons = set()

        # Pending button events (wait a bit to see if it's a combo)
        self.pending_button_events = []
        self.combo_check_delay = 0.02  # 20ms delay to detect combos

        # Show all button mappings
        self.show_mappings()

        print("\n✓ Ready! Press Ctrl+C to quit\n")

    def show_mappings(self):
        """Display all button and CC mappings at startup"""
        print("\n" + "=" * 70)
        print("BUTTON MAPPINGS (MIDI Notes)")
        print("=" * 70)
        print(f"{'Button':<20} {'Note (Dec)':<12} {'Note (Hex)':<12} {'Note Name':<10}")
        print("-" * 70)

        # Button names for reference
        button_names = {
            0: "A Button", 1: "B Button", 2: "X Button", 3: "Y Button",
            4: "LB (Left Bumper)", 5: "RB (Right Bumper)",
            6: "Back/Select", 7: "Start",
            8: "L3 (L-Stick Click)", 9: "R3 (R-Stick Click)",
            10: "Guide/Home", 11: "D-Pad Up", 12: "D-Pad Down",
            13: "D-Pad Left", 14: "D-Pad Right"
        }

        for button_id in sorted(BUTTON_NOTES.keys()):
            note = BUTTON_NOTES[button_id]
            note_name = note_number_to_name(note)
            btn_name = button_names.get(button_id, f"Button {button_id}")
            print(f"{btn_name:<20} {note:<12} 0x{note:02X}          {note_name:<10}")

        print("\n" + "=" * 70)
        print("M BUTTON COMBOS (MIDI Notes)")
        print("=" * 70)
        print(f"{'M Button':<20} {'Combo':<20} {'Note (Dec)':<12} {'Note Name':<10}")
        print("-" * 70)

        combo_button_names = {0: "A", 1: "B", 2: "X", 3: "Y", 4: "LB", 5: "RB",
                              6: "Back", 7: "Start", 8: "L3", 9: "R3", 10: "Guide"}
        for combo_name in sorted(self.combo_notes.keys()):
            combo_buttons = self.combo_definitions[combo_name]
            button_labels = "+".join(combo_button_names.get(b, str(b)) for b in sorted(combo_buttons))
            note = self.combo_notes[combo_name]
            note_name = note_number_to_name(note)
            print(f"{combo_name:<20} {button_labels:<20} {note:<12} {note_name:<10}")

        print("\n" + "=" * 70)
        print("ANALOG MAPPINGS (MIDI CC)")
        print("=" * 70)
        print(f"{'Control':<20} {'CC# (Dec)':<12} {'CC# (Hex)':<12}")
        print("-" * 70)

        for control_name, cc_num in CC_MAPPING.items():
            display_name = control_name.replace('_', ' ').title()
            print(f"{display_name:<20} {cc_num:<12} 0x{cc_num:02X}")

        print("=" * 70)

    def setup_midi(self):
        """Setup MIDI output port"""
        print("\nAvailable MIDI outputs:")
        available_ports = mido.get_output_names()
        for i, port in enumerate(available_ports):
            print(f"  {i}: {port}")

        # Try to open Bome virtual port
        try:
            self.midi_out = mido.open_output(MIDI_PORT_NAME)
            print(f"\n✓ Connected to MIDI port: {MIDI_PORT_NAME}")
        except:
            print(f"\nWARNING: Could not open '{MIDI_PORT_NAME}'")
            if available_ports:
                print(f"Using first available port: {available_ports[0]}")
                self.midi_out = mido.open_output(available_ports[0])
            else:
                print("ERROR: No MIDI outputs available!")
                sys.exit(1)

    def map_analog_to_midi(self, value, min_val=-1.0, max_val=1.0):
        """Convert analog stick value (-1 to 1) to MIDI CC value (0 to 127)"""
        normalized = (value - min_val) / (max_val - min_val)
        midi_value = int(normalized * 127)
        return max(0, min(127, midi_value))  # Clamp to 0-127

    def send_note(self, note, velocity, on=True):
        """Send MIDI Note On (always use Note On, even for release with velocity 0)"""
        # Always use note_on message type, with velocity 0 for release
        # This makes it easier to filter in Bome (all messages are 90 xx yy)
        msg = mido.Message('note_on', channel=MIDI_CHANNEL, note=note, velocity=velocity)
        self.midi_out.send(msg)

        # Show detailed MIDI info
        status = "ON " if velocity > 0 else "OFF"
        note_name = note_number_to_name(note)
        status_byte = 0x90  # Always Note On status

        print(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        print(f"Note {status}: {note_name}")
        print(f"  Decimal: Note={note}, Velocity={velocity}")
        print(f"  Hex:     {status_byte:02X} {note:02X} {velocity:02X}")
        print(f"  Bome shows: {status_byte:02X} {note:02X} {velocity:02X}")
        print(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")

    def send_cc(self, cc_num, value):
        """Send MIDI CC message"""
        msg = mido.Message('control_change', channel=MIDI_CHANNEL, control=cc_num, value=value)
        self.midi_out.send(msg)

        # Show detailed MIDI info
        status_byte = 0xB0  # CC = 0xB0

        print(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        print(f"Control Change: CC#{cc_num}")
        print(f"  Decimal: CC={cc_num}, Value={value}")
        print(f"  Hex:     {status_byte:02X} {cc_num:02X} {value:02X}")
        print(f"  Bome shows: {status_byte:02X} {cc_num:02X} {value:02X}")
        print(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")

    def check_combos(self):
        """Check if any button combos are active and handle them"""
        # Get currently pressed buttons
        pressed_buttons = frozenset([btn for btn, state in self.button_states.items() if state])

        # Check each combo definition
        for combo_name, combo_buttons in self.combo_definitions.items():
            combo_active = combo_buttons.issubset(pressed_buttons)

            if combo_active and combo_name not in self.active_combos:
                # Combo just became active - send Note On
                note = self.combo_notes[combo_name]
                self.send_note(note, 127, on=True)
                self.active_combos.add(combo_name)
                self.combo_consumed_buttons.update(combo_buttons)
                print(f"  >>> {combo_name} COMBO ACTIVATED <<<")

            elif not combo_active and combo_name in self.active_combos:
                # Combo just became inactive - send Note Off
                note = self.combo_notes[combo_name]
                self.send_note(note, 0, on=False)
                self.active_combos.remove(combo_name)
                # Clear consumed buttons for this combo
                self.combo_consumed_buttons.difference_update(combo_buttons)
                print(f"  >>> {combo_name} COMBO RELEASED <<<")

    def handle_button(self, button_id, pressed):
        """Handle button press/release"""
        # Update button state first
        self.button_states[button_id] = pressed

        # FIRST: Check for combos before sending any individual button events
        old_combos = self.active_combos.copy()
        self.check_combos()
        new_combos = self.active_combos

        # If a new combo just activated, don't send individual button events
        if new_combos != old_combos:
            # A combo state changed - consumed buttons are already updated
            return

        # Only send individual button events if this button is NOT part of an active combo
        if button_id not in self.combo_consumed_buttons and button_id in BUTTON_NOTES:
            number = BUTTON_NOTES[button_id]
            value = 127 if pressed else 0

            # D-Pad buttons send CC messages (like Korg controller)
            if button_id in self.cc_buttons:
                # Send CC 127 on press, CC 0 on release (like nanoKontrol2)
                self.send_cc(number, value)
            else:
                # Other buttons send Note messages
                self.send_note(number, value, on=pressed)

    def handle_analog(self, control_name, value, threshold=0.05):
        """Handle analog control changes"""
        if control_name in CC_MAPPING:
            # Only send if value changed significantly (reduce MIDI spam)
            prev_value = self.prev_analog.get(control_name, None)
            if prev_value is None or abs(value - prev_value) > threshold:
                midi_value = self.map_analog_to_midi(value)
                self.send_cc(CC_MAPPING[control_name], midi_value)
                self.prev_analog[control_name] = value

    def run(self):
        """Main loop - read controller and send MIDI"""
        clock = pygame.time.Clock()

        try:
            while True:
                # Process pygame events
                for event in pygame.event.get():

                    # Button events
                    if event.type == pygame.JOYBUTTONDOWN:
                        self.handle_button(event.button, True)

                    elif event.type == pygame.JOYBUTTONUP:
                        self.handle_button(event.button, False)

                    # Axis events (analog sticks and triggers)
                    elif event.type == pygame.JOYAXISMOTION:
                        # Xbox controller typical axis mapping:
                        # 0: Left stick X, 1: Left stick Y
                        # 2: Right stick X, 3: Right stick Y
                        # 4: Left trigger, 5: Right trigger

                        axis_map = {
                            0: 'left_stick_x',
                            1: 'left_stick_y',
                            2: 'right_stick_x',
                            3: 'right_stick_y',
                            4: 'left_trigger',
                            5: 'right_trigger',
                        }

                        if event.axis in axis_map:
                            control_name = axis_map[event.axis]
                            self.handle_analog(control_name, event.value)

                # Limit loop rate to reduce CPU usage
                clock.tick(60)  # 60 Hz polling rate

        except KeyboardInterrupt:
            print("\n\nShutting down...")
            self.cleanup()

    def cleanup(self):
        """Clean up resources"""
        # Send Note Off for any active notes
        for button_id, pressed in self.button_states.items():
            if pressed and button_id in BUTTON_NOTES:
                self.send_note(BUTTON_NOTES[button_id], 0, on=False)

        # Close MIDI port
        if hasattr(self, 'midi_out'):
            self.midi_out.close()

        # Quit pygame
        pygame.quit()
        print("✓ Cleanup complete. Goodbye!")

if __name__ == "__main__":
    print("=" * 60)
    print("  EasySMX X20 Controller to MIDI Bridge")
    print("=" * 60)

    bridge = GamepadToMIDI()
    bridge.run()
