#!/usr/bin/env python3

import sys
import time
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox

import serial
import serial.tools.list_ports


BAUDRATE = 9600

APP_NAME = "HF 1x4 Antenna Selector"
APP_VERSION = "1.0 (July 2026)"
APP_AUTHOR = "Andrzej SP5GW"
APP_DESCRIPTION_LINE_1 = "This software is compatible with:"
APP_DESCRIPTION_LINE_2 = "4 channel USB serial relay board based on CH340 chip"
APP_DESCRIPTION_LINE_3 = "AT-14 - 4 port antenna selector"

PROTOCOL = "CH340 LCUS-4 type"

# GUI background color.
# Common default is around #f0f0f0. This one is slightly darker.
BACKGROUND_COLOR = "#d9d9d9"

# Delay between turning all relays OFF and turning selected relay ON.
# This gives break-before-make switching, useful for RF antenna switching.
BREAK_BEFORE_MAKE_DELAY = 0.3

# GUI text for antenna selection state.
SELECTED_TEXT = "SELECTED"
NOT_SELECTED_TEXT = "---"

# Initial relay state after connecting.
# Set to 1, 2, 3, or 4 to select that antenna after connection.
# Set to None to leave all antennas not selected after connection.
INITIAL_RELAY_ON = 1

# User-defined antenna labels shown on GUI buttons and status messages.
# Change only these values to rename the buttons.

# Defaults:
# ANT_LABELS = {
#     1: "ANT 1",
#     2: "ANT 2",
#     3: "ANT 3",
#     4: "ANT 4",
# }

ANT_LABELS = {
    1: "ENDFED 80-10m",
    2: "DBZZ 17m",
    3: "DBZZ 12m",
    4: "GP 10m",
}

#CONFIG_FILE = Path(__file__).resolve().with_name("config.txt")

if getattr(sys, "frozen", False):
    # PyInstaller EXE: config.txt next to the executable
    APP_DIRECTORY = Path(sys.executable).resolve().parent
else:
    # Normal Python script: config.txt next to the script
    APP_DIRECTORY = Path(__file__).resolve().parent

CONFIG_FILE = APP_DIRECTORY / "config.txt"

MAX_ANT_LABEL_LENGTH = 13

def resource_path(filename):
    """Return a resource path that works from source and PyInstaller builds."""
    base_path = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base_path / filename


ICON_FILE = resource_path("antenna.ico")


def set_window_icon(window):
    """Set the application icon when the icon file is available."""
    try:
        window.iconbitmap(str(ICON_FILE))
    except tk.TclError:
        pass


def load_antenna_labels():
    """Load user-defined antenna labels from config.txt, if available."""
    if not CONFIG_FILE.is_file():
        return

    loaded_labels = {}

    try:
        with CONFIG_FILE.open("r", encoding="utf-8") as config_file:
            for raw_line in config_file:
                line = raw_line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue

                key, value = line.split("=", 1)
                key = key.strip().upper()
                value = value.strip()

                if key in ("ANT1", "ANT2", "ANT3", "ANT4"):
                    relay = int(key[-1])
                    if value and len(value) <= MAX_ANT_LABEL_LENGTH:
                        loaded_labels[relay] = value

    except OSError:
        return

    if all(relay in loaded_labels for relay in range(1, 5)):
        ANT_LABELS.update(loaded_labels)


def save_antenna_labels(labels):
    """Save antenna labels to config.txt in the script directory."""
    temporary_file = CONFIG_FILE.with_suffix(".tmp")

    with temporary_file.open("w", encoding="utf-8", newline="\n") as config_file:
        for relay in range(1, 5):
            config_file.write(f"ANT{relay}={labels[relay]}\n")

    temporary_file.replace(CONFIG_FILE)


def relay_command(relay: int, state: int) -> bytes:
    """
    Build command for CH340 USB relay board.

    relay: 1..4
    state: 0 = OFF, 1 = ON

    Protocol:
        A0 relay state checksum
    """
    if relay not in (1, 2, 3, 4):
        raise ValueError("Relay must be 1, 2, 3, or 4")

    if state not in (0, 1):
        raise ValueError("State must be 0 or 1")

    checksum = (0xA0 + relay + state) & 0xFF
    return bytes([0xA0, relay, state, checksum])


def ant_label(relay: int) -> str:
    """Return user-defined antenna label."""
    return ANT_LABELS.get(relay, f"ANT{relay}")


class RelayGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("USB CH340 4-ANT Antenna Selector")
        self.root.resizable(False, False)
        self.root.configure(bg=BACKGROUND_COLOR)
        set_window_icon(self.root)

        load_antenna_labels()

        self.serial_port = None
        self.port_map = {}

        # Software-assumed state.
        # Your board does not provide safe relay readback.
        self.relay_states = {
            1: False,
            2: False,
            3: False,
            4: False,
        }

        self.port_var = tk.StringVar()

        self.buttons = {}
        self.default_button_bg = None

        self.build_gui()
        self.refresh_ports()

        self.root.protocol("WM_DELETE_WINDOW", self.quit_app)

    def build_gui(self):
        main_frame = tk.Frame(self.root, padx=10, pady=10, bg=BACKGROUND_COLOR)
        main_frame.pack()

        port_frame = tk.Frame(main_frame, bg=BACKGROUND_COLOR)
        port_frame.pack(fill="x", pady=(0, 10))

        tk.Label(
            port_frame,
            text="Serial Port:",
            bg=BACKGROUND_COLOR
        ).grid(row=0, column=0, sticky="w")

        self.port_combo = ttk.Combobox(
            port_frame,
            textvariable=self.port_var,
            width=65,
            state="readonly"
        )
        self.port_combo.grid(row=0, column=1, padx=5)

        tk.Button(
            port_frame,
            text="Refresh",
            command=self.refresh_ports,
            width=10
        ).grid(row=0, column=2, padx=5)

        tk.Button(
            port_frame,
            text="Connect",
            command=self.connect,
            width=10
        ).grid(row=0, column=3, padx=5)

        tk.Button(
            port_frame,
            text="Disconnect",
            command=self.disconnect,
            width=10
        ).grid(row=0, column=4, padx=5)

        self.status_label = tk.Label(
            main_frame,
            text="Serial port not connected",
            fg="red",
            bg=BACKGROUND_COLOR,
            anchor="w"
        )
        self.status_label.pack(fill="x", pady=(0, 10))

        relay_frame = tk.Frame(main_frame, bg=BACKGROUND_COLOR)
        relay_frame.pack(pady=10)

        for relay in range(1, 5):
            btn = tk.Button(
                relay_frame,
                text=f"{ant_label(relay)}\n{NOT_SELECTED_TEXT}",
                width=14,
                height=4,
                command=lambda r=relay: self.select_relay(r)
            )
            btn.grid(row=0, column=relay - 1, padx=5)

            if self.default_button_bg is None:
                self.default_button_bg = btn.cget("bg")

            self.buttons[relay] = btn

        bottom_frame = tk.Frame(main_frame, bg=BACKGROUND_COLOR)
        bottom_frame.pack(fill="x", pady=(10, 0))

        tk.Button(
            bottom_frame,
            text="Settings",
            command=self.show_settings,
            width=15
        ).pack(side="left")

        tk.Button(
            bottom_frame,
            text="Quit",
            command=self.quit_app,
            width=15
        ).pack(side="right")

        tk.Button(
            bottom_frame,
            text="About",
            command=self.show_about,
            width=15
        ).pack(side="right", padx=5)

    def refresh_ports(self):
        ports = list(serial.tools.list_ports.comports())

        self.port_map = {}
        display_names = []

        for p in ports:
            # Example:
            # COM5 - USB-SERIAL CH340 (COM5)
            display_name = f"{p.device} - {p.description}"

            self.port_map[display_name] = p.device
            display_names.append(display_name)

        self.port_combo["values"] = display_names

        if not display_names:
            self.port_var.set("")
            self.status_label.config(
                text="No serial ports found",
                fg="red"
            )
            return

        # Automatically prefer CH340 if present.
        selected = None

        for display_name in display_names:
            upper_name = display_name.upper()
            if "CH340" in upper_name or "USB-SERIAL" in upper_name:
                selected = display_name
                break

        if selected is None:
            selected = display_names[0]

        self.port_var.set(selected)

    def connect(self):
        selected_port_text = self.port_var.get()

        if not selected_port_text:
            messagebox.showerror("Error", "No serial port selected.")
            return

        port = self.port_map.get(selected_port_text)

        if not port:
            messagebox.showerror("Error", "Selected serial port is invalid.")
            return

        try:
            # Close existing connection first, if any.
            if self.serial_port and self.serial_port.is_open:
                self.serial_port.close()

            self.serial_port = serial.Serial(
                port=port,
                baudrate=BAUDRATE,
                bytesize=8,
                parity="N",
                stopbits=1,
                timeout=1
            )

            time.sleep(0.2)

            # Set configured initial state after connecting.
            if not self.set_initial_state():
                self.disconnect()
                return

            self.status_label.config(
                text=f"Serial port {port} connected",
                fg="green"
            )

        except Exception as e:
            self.serial_port = None
            messagebox.showerror("Connection Error", str(e))
            self.status_label.config(
                text="Connection failed",
                fg="red"
            )

    def disconnect(self):
        try:
            if self.serial_port and self.serial_port.is_open:
                # Set all relays OFF before disconnecting.
                self.force_all_off()
                self.serial_port.close()
        except Exception:
            pass

        self.serial_port = None

        self.status_label.config(
            text="Serial port not connected",
            fg="red"
        )

    def send_relay_command(self, relay: int, state: int) -> bool:
        if not self.serial_port or not self.serial_port.is_open:
            messagebox.showerror("Error", "Serial port is not connected.")
            return False

        try:
            cmd = relay_command(relay, state)
            self.serial_port.write(cmd)
            self.serial_port.flush()
            time.sleep(0.05)
            return True

        except Exception as e:
            messagebox.showerror("Serial Error", str(e))
            return False

    def force_all_off(self) -> bool:
        """
        Turn all relays OFF.

        Used:
        - before setting the initial state
        - before selecting a relay
        - before disconnecting
        - before quitting
        """
        for relay in range(1, 5):
            if not self.send_relay_command(relay, 0):
                return False
            time.sleep(0.1)

        for relay in range(1, 5):
            self.relay_states[relay] = False

        self.update_all_buttons()
        return True

    def set_initial_state(self) -> bool:
        """
        Set relays to configured initial state.

        Default with INITIAL_RELAY_ON = 1:
            ANT1 selected
            ANT2 not selected
            ANT3 not selected
            ANT4 not selected
        """
        if INITIAL_RELAY_ON not in (None, 1, 2, 3, 4):
            messagebox.showerror(
                "Configuration Error",
                "INITIAL_RELAY_ON must be None, 1, 2, 3, or 4."
            )
            return False

        # First force all relays OFF.
        if not self.force_all_off():
            return False

        # If INITIAL_RELAY_ON is None, leave all antennas not selected.
        if INITIAL_RELAY_ON is None:
            return True

        time.sleep(BREAK_BEFORE_MAKE_DELAY)

        # Turn selected initial relay ON.
        if not self.send_relay_command(INITIAL_RELAY_ON, 1):
            return False

        self.relay_states[INITIAL_RELAY_ON] = True
        self.update_all_buttons()

        return True

    def select_relay(self, relay: int):
        """
        Allow only one relay ON at a time.

        Behavior:
        - If selected relay is OFF:
            all relays OFF first,
            wait,
            selected relay ON.

        - If selected relay is already ON:
            do nothing.
        """
        if not self.serial_port or not self.serial_port.is_open:
            messagebox.showerror("Error", "Serial port is not connected.")
            return

        # If selected antenna is already selected, do nothing.
        if self.relay_states[relay]:
            return

        # Otherwise, enforce only one relay ON.
        if not self.force_all_off():
            return

        time.sleep(BREAK_BEFORE_MAKE_DELAY)

        if not self.send_relay_command(relay, 1):
            return

        self.relay_states[relay] = True
        self.update_all_buttons()

    def update_button(self, relay: int):
        label = ant_label(relay)

        if self.relay_states[relay]:
            self.buttons[relay].config(
                text=f"{label}\n{SELECTED_TEXT}",
                bg="lightgreen"
            )
        else:
            self.buttons[relay].config(
                text=f"{label}\n{NOT_SELECTED_TEXT}",
                bg=self.default_button_bg
            )

    def update_all_buttons(self):
        for relay in range(1, 5):
            self.update_button(relay)

    def show_settings(self):
        settings_window = tk.Toplevel(self.root)
        settings_window.title("Settings")
        settings_window.resizable(False, False)
        settings_window.configure(bg=BACKGROUND_COLOR)
        set_window_icon(settings_window)
        settings_window.transient(self.root)
        settings_window.grab_set()

        content_frame = tk.Frame(
            settings_window,
            padx=12,
            pady=12,
            bg=BACKGROUND_COLOR
        )
        content_frame.pack(fill="both", expand=True)

        tk.Label(
            content_frame,
            text="Antenna Port Labels:",
            bg=BACKGROUND_COLOR,
        ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 8))

        label_vars = {}
        validation_command = settings_window.register(
            lambda proposed: len(proposed) <= MAX_ANT_LABEL_LENGTH
        )

        def enforce_max_length(label_var):
            value = label_var.get()
            if len(value) > MAX_ANT_LABEL_LENGTH:
                label_var.set(value[:MAX_ANT_LABEL_LENGTH])

        for relay in range(1, 5):
            tk.Label(
                content_frame,
                text=f"Ant{relay}:",
                bg=BACKGROUND_COLOR
            ).grid(row=relay, column=0, sticky="e", padx=(0, 8), pady=4)

            label_var = tk.StringVar(value=ant_label(relay)[:MAX_ANT_LABEL_LENGTH])
            label_var.trace_add(
                "write",
                lambda *_args, var=label_var: enforce_max_length(var)
            )
            label_vars[relay] = label_var

            entry = tk.Entry(
                content_frame,
                textvariable=label_var,
                width=20,
                validate="key",
                validatecommand=(validation_command, "%P")
            )
            entry.grid(row=relay, column=1, sticky="w", pady=4)

            if relay == 1:
                entry.focus_set()
                entry.selection_range(0, tk.END)

        button_frame = tk.Frame(content_frame, bg=BACKGROUND_COLOR)
        button_frame.grid(
            row=5,
            column=0,
            columnspan=2,
            sticky="e",
            pady=(12, 0)
        )

        def restore_defaults():
            for relay in range(1, 5):
                label_vars[relay].set(f"Ant{relay}")

        def save_settings():
            new_labels = {
                relay: label_vars[relay].get().strip()
                for relay in range(1, 5)
            }

            if any(not label for label in new_labels.values()):
                messagebox.showerror(
                    "Configuration Error",
                    "Antenna port labels cannot be empty.",
                    parent=settings_window
                )
                return

            try:
                save_antenna_labels(new_labels)
            except OSError as error:
                messagebox.showerror(
                    "Save Error",
                    f"Could not save configuration:\n{error}",
                    parent=settings_window
                )
                return

            ANT_LABELS.update(new_labels)
            self.update_all_buttons()

        tk.Button(
            button_frame,
            text="Default",
            command=restore_defaults,
            width=10
        ).pack(side="left", padx=(0, 5))

        tk.Button(
            button_frame,
            text="Save",
            command=save_settings,
            width=10
        ).pack(side="left", padx=(0, 5))

        tk.Button(
            button_frame,
            text="Exit",
            command=settings_window.destroy,
            width=10
        ).pack(side="left")

        settings_window.protocol("WM_DELETE_WINDOW", settings_window.destroy)
        settings_window.wait_visibility()
        settings_window.focus_set()

    def show_about(self):
        if INITIAL_RELAY_ON is None:
            initial_state = "No antenna selected"
        else:
            initial_state = f"{ant_label(INITIAL_RELAY_ON)} selected"

        messagebox.showinfo(
            "About",
            f"{APP_NAME}\n"
            f"Version: {APP_VERSION}\n"
            f"Author: {APP_AUTHOR}\n\n"

            f"{APP_DESCRIPTION_LINE_1}\n"
            f"{APP_DESCRIPTION_LINE_2}\n"
            f"{APP_DESCRIPTION_LINE_3}\n\n"

            f"Serial protocol: {PROTOCOL}\n"
            f"Baudrate: {BAUDRATE}\n"
            f"Break-before-make delay: {BREAK_BEFORE_MAKE_DELAY} s\n\n"

            f"Initial state: {initial_state}"
        )

    def quit_app(self):
        if self.serial_port and self.serial_port.is_open:
            self.force_all_off()

        self.disconnect()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = RelayGUI(root)
    root.mainloop()