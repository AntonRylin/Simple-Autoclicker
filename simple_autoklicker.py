import sys
import os
import time
import threading
import tkinter as tk
from tkinter import messagebox
import ctypes
import platform
from pynput import mouse, keyboard

# Setup DPI Awareness for precise multi-screen coordinates
def set_dpi_awareness():
    if platform.system() == "Windows":
        try:
            # PROCESS_PER_MONITOR_DPI_AWARE = 2
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception:
            try:
                ctypes.windll.user32.SetProcessDPIAware()
            except Exception:
                pass

set_dpi_awareness()

# App States
STATE_IDLE = "Idle"
STATE_RECORDING = "Recording"
STATE_PLAYING_ONCE = "Playing Once"
STATE_PLAYING_LOOP = "Playing Loop"

class AutoklickerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Simple Autoklicker")
        self.root.geometry("460x520")
        self.root.resizable(False, True)
        
        # Premium Dark Theme Colors
        self.bg_color = "#181825"      # Deep dark base
        self.card_bg = "#313244"       # Dark surface/card
        self.fg_color = "#cdd6f4"      # Off-white text
        self.fg_sub = "#a6adc8"        # Soft gray text
        self.accent_blue = "#89b4fa"   # Primary blue
        self.accent_green = "#a6e3a1"  # Success green
        self.accent_red = "#f38ba8"    # Warning/Recording red
        
        self.root.configure(bg=self.bg_color)
        
        # State Management
        self.state = STATE_IDLE
        self.recorded_events = []
        self.last_event_time = 0.0
        self.is_playing = False
        
        self.mouse_controller = mouse.Controller()
        self.keyboard_controller = keyboard.Controller()
        self.mouse_listener = None
        self.keyboard_recording_listener = None
        self.currently_pressed_keys = set()
        self.playback_thread = None
        
        # Build Interface
        self.setup_ui()
        
        # Start Global Hotkeys Thread
        self.hotkeys = keyboard.GlobalHotKeys({
            '<ctrl>+1': self.start_recording_from_hotkey,
            '<ctrl>+2': self.stop_recording_from_hotkey,
            '<ctrl>+3': self.stop_macro_from_hotkey
        })
        self.hotkeys.start()
        
        # Bind Close Event
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        
    def setup_ui(self):
        # Header Section
        title_frame = tk.Frame(self.root, bg=self.bg_color)
        title_frame.pack(fill=tk.X, pady=(15, 5))
        
        title_lbl = tk.Label(title_frame, text="SIMPLE AUTOKLICKER", 
                             font=("Segoe UI", 16, "bold"), fg=self.accent_blue, bg=self.bg_color)
        title_lbl.pack()
        
        sub_lbl = tk.Label(title_frame, text="Accurate multi-monitor click recorder & player", 
                           font=("Segoe UI", 9, "italic"), fg=self.fg_sub, bg=self.bg_color)
        sub_lbl.pack()

        # Keyboard Guide Card
        guide_card = tk.Frame(self.root, bg=self.card_bg, bd=0)
        guide_card.pack(fill=tk.X, padx=30, pady=5)
        
        inner_guide = tk.Frame(guide_card, bg=self.card_bg, padx=15, pady=15)
        inner_guide.pack(fill=tk.BOTH)
        
        guide_title = tk.Label(inner_guide, text="HOTKEYS", 
                               font=("Segoe UI", 10, "bold"), fg=self.fg_color, bg=self.card_bg)
        guide_title.pack(anchor="w", pady=(0, 5))
        
        g1 = tk.Label(inner_guide, text="[Ctrl + 1]  →  Start recording", 
                      font=("Consolas", 10, "bold"), fg=self.accent_blue, bg=self.card_bg)
        g1.pack(anchor="w", pady=2)
        
        g2 = tk.Label(inner_guide, text="[Ctrl + 2]  →  Stop recording", 
                      font=("Consolas", 10, "bold"), fg=self.accent_red, bg=self.card_bg)
        g2.pack(anchor="w", pady=2)
        
        g3 = tk.Label(inner_guide, text="[Ctrl + 3]  →  Stop macro playback", 
                      font=("Consolas", 10, "bold"), fg=self.accent_green, bg=self.card_bg)
        g3.pack(anchor="w", pady=2)

        # Status & Stats Card
        status_card = tk.Frame(self.root, bg=self.card_bg, bd=0)
        status_card.pack(fill=tk.X, padx=30, pady=5)
        
        inner_status = tk.Frame(status_card, bg=self.card_bg, padx=15, pady=12)
        inner_status.pack(fill=tk.BOTH)
        
        state_row = tk.Frame(inner_status, bg=self.card_bg)
        state_row.pack(fill=tk.X)
        
        status_title = tk.Label(state_row, text="Status: ", font=("Segoe UI", 10, "bold"), fg=self.fg_color, bg=self.card_bg)
        status_title.pack(side=tk.LEFT)
        
        self.status_val = tk.Label(state_row, text="Idle", font=("Segoe UI", 10, "bold"), fg=self.fg_color, bg=self.card_bg)
        self.status_val.pack(side=tk.LEFT)
        
        self.count_val = tk.Label(inner_status, text="0 clicks recorded", font=("Segoe UI", 9), fg=self.fg_sub, bg=self.card_bg)
        self.count_val.pack(anchor="w", pady=(5, 0))

        # Control Panel Buttons
        btn_frame = tk.Frame(self.root, bg=self.bg_color)
        btn_frame.pack(fill=tk.X, padx=30, pady=(10, 10))
        
        btn_frame.columnconfigure(0, weight=1)
        btn_frame.columnconfigure(1, weight=1)
        
        self.btn_run_once = self.create_button(btn_frame, "Run Macro Once", self.run_once, self.accent_blue, 0, 0)
        self.btn_run_loop = self.create_button(btn_frame, "Run Infinitely", self.run_loop, self.accent_green, 0, 1)
        
        self.btn_stop = tk.Button(btn_frame, text="Stop Macro", command=self.stop_macro,
                                  font=("Segoe UI", 10, "bold"), fg="#ffffff", bg=self.accent_red,
                                  relief="flat", bd=0, activebackground=self.accent_red, activeforeground="#ffffff",
                                  pady=10)
        self.btn_stop.grid(row=1, column=0, columnspan=2, sticky="nsew", pady=(10, 0))
        
        # Stop Button Hover Actions
        self.btn_stop.bind("<Enter>", lambda e: self.btn_stop.config(bg="#f49fb6") if self.btn_stop['state'] == tk.NORMAL else None)
        self.btn_stop.bind("<Leave>", lambda e: self.btn_stop.config(bg=self.accent_red) if self.btn_stop['state'] == tk.NORMAL else None)
        
        self.update_ui_state()

    def create_button(self, parent, text, command, color, row, col):
        btn = tk.Button(parent, text=text, command=command,
                        font=("Segoe UI", 10, "bold"), fg="#ffffff", bg=color,
                        relief="flat", bd=0, activebackground=color, activeforeground="#ffffff",
                        pady=10)
        btn.grid(row=row, column=col, sticky="nsew", padx=(5 if col == 1 else 0, 5 if col == 0 else 0))
        
        def on_enter(e):
            if btn['state'] == tk.NORMAL:
                btn.config(bg=self.lighten_color(color, 20))
        def on_leave(e):
            if btn['state'] == tk.NORMAL:
                btn.config(bg=color)
                
        btn.bind("<Enter>", on_enter)
        btn.bind("<Leave>", on_leave)
        return btn

    def lighten_color(self, hex_color, amount):
        hex_color = hex_color.lstrip('#')
        r, g, b = int(hex_color[0:2], 16), int(hex_color[2:4], 16), int(hex_color[4:6], 16)
        r = min(255, r + amount)
        g = min(255, g + amount)
        b = min(255, b + amount)
        return f"#{r:02x}{g:02x}{b:02x}"

    def update_ui_state(self):
        if self.state == STATE_IDLE:
            self.status_val.config(text="Idle", fg=self.fg_color)
            num_events = len(self.recorded_events)
            
            mouse_count = sum(1 for e in self.recorded_events if e.get('type') == 'mouse' and e.get('pressed'))
            kbd_count = sum(1 for e in self.recorded_events if e.get('type') == 'keyboard' and e.get('pressed'))
            self.count_val.config(text=f"{mouse_count} clicks, {kbd_count} WASD presses recorded ({num_events} raw events)")
            
            if num_events > 0:
                self.btn_run_once.config(state=tk.NORMAL, bg=self.accent_blue)
                self.btn_run_loop.config(state=tk.NORMAL, bg=self.accent_green)
            else:
                self.btn_run_once.config(state=tk.DISABLED, bg="#45475a")
                self.btn_run_loop.config(state=tk.DISABLED, bg="#45475a")
            
            self.btn_stop.config(state=tk.DISABLED, bg="#45475a")
            
        elif self.state == STATE_RECORDING:
            self.status_val.config(text="Recording...", fg=self.accent_red)
            num_events = len(self.recorded_events)
            mouse_count = sum(1 for e in self.recorded_events if e.get('type') == 'mouse' and e.get('pressed'))
            kbd_count = sum(1 for e in self.recorded_events if e.get('type') == 'keyboard' and e.get('pressed'))
            self.count_val.config(text=f"Recording: {mouse_count} clicks, {kbd_count} WASD ({num_events} raw events)")
            
            self.btn_run_once.config(state=tk.DISABLED, bg="#45475a")
            self.btn_run_loop.config(state=tk.DISABLED, bg="#45475a")
            self.btn_stop.config(state=tk.DISABLED, bg="#45475a")
            
        elif self.state in [STATE_PLAYING_ONCE, STATE_PLAYING_LOOP]:
            status_text = "Playing (Once)" if self.state == STATE_PLAYING_ONCE else "Playing (Infinite Loop)"
            self.status_val.config(text=status_text, fg=self.accent_green)
            self.btn_run_once.config(state=tk.DISABLED, bg="#45475a")
            self.btn_run_loop.config(state=tk.DISABLED, bg="#45475a")
            self.btn_stop.config(state=tk.NORMAL, bg=self.accent_red)

    # Thread-Safe Hotkey Event Handling
    def start_recording_from_hotkey(self):
        self.root.after(0, self.start_recording)
        
    def stop_recording_from_hotkey(self):
        self.root.after(0, self.stop_recording)

    def stop_macro_from_hotkey(self):
        self.root.after(0, self.stop_macro)

    def start_recording(self):
        if self.state in [STATE_PLAYING_ONCE, STATE_PLAYING_LOOP, STATE_RECORDING]:
            return
            
        self.state = STATE_RECORDING
        self.recorded_events = []
        self.currently_pressed_keys.clear()
        self.last_event_time = time.time()
        
        # Start low-level mouse hook listener
        self.mouse_listener = mouse.Listener(on_click=self.on_click)
        self.mouse_listener.start()
        
        # Start low-level keyboard hook listener for WASD recording
        self.keyboard_recording_listener = keyboard.Listener(
            on_press=self.on_key_press,
            on_release=self.on_key_release
        )
        self.keyboard_recording_listener.start()
        
        self.update_ui_state()

    def stop_recording(self):
        if self.state != STATE_RECORDING:
            return
            
        self.state = STATE_IDLE
        
        if self.mouse_listener:
            self.mouse_listener.stop()
            self.mouse_listener = None
            
        if self.keyboard_recording_listener:
            self.keyboard_recording_listener.stop()
            self.keyboard_recording_listener = None
            
        self.update_ui_state()

    def record_event(self, event_data):
        now = time.time()
        delay = now - self.last_event_time
        self.last_event_time = now
        
        event_data['delay'] = delay
        self.recorded_events.append(event_data)
        
        # Trigger UI update on the main thread
        self.root.after(0, self.update_ui_state)

    def on_click(self, x, y, button, pressed):
        if self.state != STATE_RECORDING:
            return
            
        self.record_event({
            'type': 'mouse',
            'x': x,
            'y': y,
            'button': button,
            'pressed': pressed
        })

    def on_key_press(self, key):
        if self.state != STATE_RECORDING:
            return
            
        try:
            char = key.char.lower() if key.char else None
        except AttributeError:
            char = None
            
        if char in ['w', 'a', 's', 'd']:
            if char not in self.currently_pressed_keys:
                self.currently_pressed_keys.add(char)
                self.record_event({
                    'type': 'keyboard',
                    'key': char,
                    'pressed': True
                })

    def on_key_release(self, key):
        if self.state != STATE_RECORDING:
            return
            
        try:
            char = key.char.lower() if key.char else None
        except AttributeError:
            char = None
            
        if char in ['w', 'a', 's', 'd']:
            if char in self.currently_pressed_keys:
                self.currently_pressed_keys.remove(char)
                self.record_event({
                    'type': 'keyboard',
                    'key': char,
                    'pressed': False
                })

    def run_once(self):
        if not self.recorded_events or self.state != STATE_IDLE:
            return
        self.state = STATE_PLAYING_ONCE
        self.update_ui_state()
        
        self.playback_thread = threading.Thread(target=self.play_macro_thread, args=(False,))
        self.playback_thread.daemon = True
        self.playback_thread.start()

    def run_loop(self):
        if not self.recorded_events or self.state != STATE_IDLE:
            return
        self.state = STATE_PLAYING_LOOP
        self.update_ui_state()
        
        self.playback_thread = threading.Thread(target=self.play_macro_thread, args=(True,))
        self.playback_thread.daemon = True
        self.playback_thread.start()

    def stop_macro(self):
        if self.state not in [STATE_PLAYING_ONCE, STATE_PLAYING_LOOP]:
            return
        self.is_playing = False

    def play_macro_thread(self, loop=False):
        self.is_playing = True
        pressed_during_playback = set()
        
        try:
            while self.is_playing:
                for event in self.recorded_events:
                    if not self.is_playing:
                        break
                        
                    # Split sleep into small responsive intervals to allow instant stops
                    delay = event['delay']
                    start_sleep = time.time()
                    while time.time() - start_sleep < delay:
                        if not self.is_playing:
                            break
                        time.sleep(0.005)
                        
                    if not self.is_playing:
                        break
                        
                    try:
                        if event['type'] == 'mouse':
                            # Move mouse and replay click action
                            self.mouse_controller.position = (event['x'], event['y'])
                            if event['pressed']:
                                self.mouse_controller.press(event['button'])
                            else:
                                self.mouse_controller.release(event['button'])
                        elif event['type'] == 'keyboard':
                            key_char = event['key']
                            if event['pressed']:
                                self.keyboard_controller.press(key_char)
                                pressed_during_playback.add(key_char)
                            else:
                                self.keyboard_controller.release(key_char)
                                pressed_during_playback.discard(key_char)
                    except Exception as e:
                        print(f"Failed to play click: {e}")
                        
                if not loop:
                    break
        finally:
            self.is_playing = False
            # Clean up key states to prevent stuck keys on premature exit
            for key_char in pressed_during_playback:
                try:
                    self.keyboard_controller.release(key_char)
                except Exception:
                    pass
            self.state = STATE_IDLE
            self.root.after(0, self.update_ui_state)

    def on_close(self):
        self.is_playing = False
        if self.mouse_listener:
            self.mouse_listener.stop()
        if self.keyboard_recording_listener:
            self.keyboard_recording_listener.stop()
        if self.hotkeys:
            self.hotkeys.stop()
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = AutoklickerApp(root)
    root.mainloop()
