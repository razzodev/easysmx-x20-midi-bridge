#!/usr/bin/env python3
"""
EasySMX X20 Controller Visualizer
Real-time visual representation of controller input for OBS streaming overlay
"""

import pygame
import sys
import math

# Colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GRAY = (100, 100, 100)
LIGHT_GRAY = (180, 180, 180)
DARK_GRAY = (50, 50, 50)
RED = (255, 50, 50)
GREEN = (50, 255, 50)
BLUE = (50, 150, 255)
YELLOW = (255, 255, 50)
ORANGE = (255, 165, 0)
PURPLE = (200, 50, 255)
TRANSPARENT_BG = (0, 255, 0)  # Chroma key green for OBS

class ControllerVisualizer:
    def __init__(self, transparent_bg=True):
        """Initialize the visualizer"""
        pygame.init()
        pygame.joystick.init()

        # Window settings
        self.width = 1200
        self.height = 600
        self.transparent_bg = transparent_bg

        # Create window
        self.screen = pygame.display.set_mode((self.width, self.height))
        pygame.display.set_caption("EasySMX X20 Controller Visualizer - OBS Overlay")

        # Check for controller
        if pygame.joystick.get_count() == 0:
            print("ERROR: No gamepad detected!")
            print("Please connect your controller and try again.")
            sys.exit(1)

        # Initialize controller
        self.gamepad = pygame.joystick.Joystick(0)
        self.gamepad.init()
        print(f"✓ Connected to: {self.gamepad.get_name()}")

        # Controller layout positions (center-based)
        self.center_x = self.width // 2
        self.center_y = self.height // 2

        # Font
        self.font_large = pygame.font.Font(None, 32)
        self.font_medium = pygame.font.Font(None, 24)
        self.font_small = pygame.font.Font(None, 18)

        # Button states
        self.button_states = {}
        self.axis_values = {}

        # FPS
        self.clock = pygame.time.Clock()
        self.fps = 60

    def draw_circle_button(self, x, y, radius, pressed, color=BLUE, label=""):
        """Draw a circular button"""
        # Outer ring
        pygame.draw.circle(self.screen, WHITE if pressed else GRAY, (x, y), radius, 3)

        # Fill when pressed
        if pressed:
            pygame.draw.circle(self.screen, color, (x, y), radius - 3)

        # Label
        if label:
            text = self.font_small.render(label, True, WHITE)
            text_rect = text.get_rect(center=(x, y))
            self.screen.blit(text, text_rect)

    def draw_bumper(self, x, y, width, height, pressed, label=""):
        """Draw a shoulder button (bumper)"""
        color = ORANGE if pressed else GRAY
        pygame.draw.rect(self.screen, color, (x, y, width, height), 0 if pressed else 2, border_radius=5)

        # Label
        if label:
            text = self.font_small.render(label, True, WHITE)
            text_rect = text.get_rect(center=(x + width//2, y + height//2))
            self.screen.blit(text, text_rect)

    def draw_trigger(self, x, y, width, height, value, label=""):
        """Draw a trigger with analog value"""
        # Background
        pygame.draw.rect(self.screen, DARK_GRAY, (x, y, width, height), border_radius=5)

        # Fill based on analog value (value is -1 to 1, but triggers are 0 to 1 typically)
        fill_value = (value + 1) / 2  # Normalize to 0-1
        fill_height = int(height * fill_value)

        if fill_height > 0:
            fill_color = (int(255 * fill_value), int(255 * (1 - fill_value)), 50)
            pygame.draw.rect(self.screen, fill_color,
                           (x, y + height - fill_height, width, fill_height),
                           border_radius=5)

        # Border
        pygame.draw.rect(self.screen, WHITE, (x, y, width, height), 2, border_radius=5)

        # Label
        text = self.font_small.render(label, True, WHITE)
        text_rect = text.get_rect(center=(x + width//2, y - 15))
        self.screen.blit(text, text_rect)

    def draw_dpad(self, x, y, size, up, down, left, right):
        """Draw D-Pad"""
        button_size = size // 3

        # Center position
        cx, cy = x, y

        # Up
        color_up = GREEN if up else GRAY
        pygame.draw.rect(self.screen, color_up,
                        (cx - button_size//2, cy - size//2, button_size, button_size),
                        0 if up else 2, border_radius=3)

        # Down
        color_down = GREEN if down else GRAY
        pygame.draw.rect(self.screen, color_down,
                        (cx - button_size//2, cy + size//2 - button_size, button_size, button_size),
                        0 if down else 2, border_radius=3)

        # Left
        color_left = GREEN if left else GRAY
        pygame.draw.rect(self.screen, color_left,
                        (cx - size//2, cy - button_size//2, button_size, button_size),
                        0 if left else 2, border_radius=3)

        # Right
        color_right = GREEN if right else GRAY
        pygame.draw.rect(self.screen, color_right,
                        (cx + size//2 - button_size, cy - button_size//2, button_size, button_size),
                        0 if right else 2, border_radius=3)

        # Center piece
        pygame.draw.circle(self.screen, DARK_GRAY, (cx, cy), button_size//2)

    def draw_joystick(self, x, y, radius, axis_x, axis_y, label="", pressed=False):
        """Draw analog stick"""
        # Outer circle (range)
        pygame.draw.circle(self.screen, GRAY, (x, y), radius, 2)

        # Stick position
        stick_x = x + int(axis_x * (radius - 10))
        stick_y = y + int(axis_y * (radius - 10))

        # Stick
        stick_color = YELLOW if pressed else BLUE
        pygame.draw.circle(self.screen, stick_color, (stick_x, stick_y), 15)
        pygame.draw.circle(self.screen, WHITE, (stick_x, stick_y), 15, 2)

        # Center dot
        pygame.draw.circle(self.screen, WHITE, (x, y), 3)

        # Label
        if label:
            text = self.font_small.render(label, True, WHITE)
            text_rect = text.get_rect(center=(x, y + radius + 20))
            self.screen.blit(text, text_rect)

    def draw_combo_indicator(self, x, y, combo_name, active):
        """Draw M button combo indicator"""
        width, height = 60, 30
        color = PURPLE if active else DARK_GRAY

        pygame.draw.rect(self.screen, color, (x, y, width, height), 0 if active else 2, border_radius=5)

        text = self.font_small.render(combo_name, True, WHITE)
        text_rect = text.get_rect(center=(x + width//2, y + height//2))
        self.screen.blit(text, text_rect)

    def detect_combos(self):
        """Detect M button combos"""
        combos = {
            'M1': (9, 0),   # R3 + A
            'M2': (10, 0),  # Guide + A
            'M3': (9, 1),   # R3 + B
            'M4': (10, 1),  # Guide + B
        }

        active_combos = []
        for name, (btn1, btn2) in combos.items():
            if self.button_states.get(btn1, False) and self.button_states.get(btn2, False):
                active_combos.append(name)

        return active_combos

    def draw(self):
        """Draw the entire controller visualization"""
        # Background
        if self.transparent_bg:
            self.screen.fill(TRANSPARENT_BG)
        else:
            self.screen.fill(BLACK)

        # Title
        title = self.font_large.render("EasySMX X20", True, WHITE)
        self.screen.blit(title, (self.width//2 - title.get_width()//2, 20))

        # === LEFT SIDE ===

        # Left Joystick
        left_x = self.axis_values.get(0, 0.0)
        left_y = self.axis_values.get(1, 0.0)
        left_pressed = self.button_states.get(8, False)
        self.draw_joystick(200, 350, 60, left_x, left_y, "L-Stick", left_pressed)

        # D-Pad
        dpad_up = self.button_states.get(11, False)
        dpad_down = self.button_states.get(12, False)
        dpad_left = self.button_states.get(13, False)
        dpad_right = self.button_states.get(14, False)
        self.draw_dpad(350, 350, 60, dpad_up, dpad_down, dpad_left, dpad_right)

        # Left Bumper
        lb_pressed = self.button_states.get(4, False)
        self.draw_bumper(150, 150, 80, 30, lb_pressed, "LB")

        # Left Trigger
        lt_value = self.axis_values.get(4, -1.0)
        self.draw_trigger(170, 80, 40, 60, lt_value, "LT")

        # === RIGHT SIDE ===

        # Right Joystick
        right_x = self.axis_values.get(2, 0.0)
        right_y = self.axis_values.get(3, 0.0)
        right_pressed = self.button_states.get(9, False)
        self.draw_joystick(1000, 350, 60, right_x, right_y, "R-Stick", right_pressed)

        # Face Buttons (A, B, X, Y)
        # Y (top)
        self.draw_circle_button(850, 280, 25, self.button_states.get(3, False), BLUE, "Y")
        # B (right)
        self.draw_circle_button(900, 330, 25, self.button_states.get(1, False), RED, "B")
        # A (bottom)
        self.draw_circle_button(850, 380, 25, self.button_states.get(0, False), GREEN, "A")
        # X (left)
        self.draw_circle_button(800, 330, 25, self.button_states.get(2, False), YELLOW, "X")

        # Right Bumper
        rb_pressed = self.button_states.get(5, False)
        self.draw_bumper(970, 150, 80, 30, rb_pressed, "RB")

        # Right Trigger
        rt_value = self.axis_values.get(5, -1.0)
        self.draw_trigger(990, 80, 40, 60, rt_value, "RT")

        # === CENTER BUTTONS ===

        # Back/Select
        back_pressed = self.button_states.get(6, False)
        self.draw_circle_button(500, 250, 20, back_pressed, LIGHT_GRAY, "◄◄")

        # Start
        start_pressed = self.button_states.get(7, False)
        self.draw_circle_button(700, 250, 20, start_pressed, LIGHT_GRAY, "►►")

        # Guide/Home
        guide_pressed = self.button_states.get(10, False)
        self.draw_circle_button(600, 280, 25, guide_pressed, WHITE, "⌂")

        # === M BUTTON COMBOS ===
        active_combos = self.detect_combos()

        combo_x = self.width - 280
        combo_y = 450

        self.draw_combo_indicator(combo_x, combo_y, "M1", "M1" in active_combos)
        self.draw_combo_indicator(combo_x + 70, combo_y, "M2", "M2" in active_combos)
        self.draw_combo_indicator(combo_x + 140, combo_y, "M3", "M3" in active_combos)
        self.draw_combo_indicator(combo_x + 210, combo_y, "M4", "M4" in active_combos)

        # Instructions
        if self.transparent_bg:
            info = self.font_small.render("OBS: Use Chroma Key filter (green screen) for transparent background", True, WHITE)
            self.screen.blit(info, (20, self.height - 30))

    def run(self):
        """Main loop"""
        print("\n" + "=" * 70)
        print("Controller Visualizer Running!")
        print("=" * 70)
        print("\nFor OBS Studio:")
        print("1. Add 'Window Capture' source")
        print("2. Select this window")
        print("3. Add 'Chroma Key' filter")
        print("4. Set key color to green (#00FF00)")
        print("\nPress Ctrl+C or close window to quit")
        print("=" * 70)

        running = True
        while running:
            # Handle events
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False

                elif event.type == pygame.JOYBUTTONDOWN:
                    self.button_states[event.button] = True

                elif event.type == pygame.JOYBUTTONUP:
                    self.button_states[event.button] = False

                elif event.type == pygame.JOYAXISMOTION:
                    self.axis_values[event.axis] = event.value

            # Draw
            self.draw()

            # Update display
            pygame.display.flip()
            self.clock.tick(self.fps)

        pygame.quit()
        print("\nVisualizer stopped.")

if __name__ == "__main__":
    print("=" * 70)
    print("  EasySMX X20 Controller Visualizer")
    print("  For OBS Streaming Overlay")
    print("=" * 70)

    # Create visualizer with transparent background (for OBS chroma key)
    visualizer = ControllerVisualizer(transparent_bg=True)
    visualizer.run()
