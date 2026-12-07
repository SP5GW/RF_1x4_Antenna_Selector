# 1x4 PC Controlled Antenna Selector

<p align="center">
<img src="./img/selector_back.jpg" width="700" height="350"/>
</p>


**HF 1x4 Antenna Selector** is a Windows desktop application for controlling a 4-port antenna selector based on a CH340 USB Serial Relay board.

Board wiring has been shown on the picture below:

<p align="center">
<img src="./img/selector_internals.jpg" width="700" height="350"/>
</p>

The application provides a simple graphical interface for selecting one of four antenna ports while ensuring **break-before-make** switching to protect RF equipment.

It can be used either as:

- a standalone Windows executable (`relay_ctrl_gui.exe`)
- a Python application (`relay_ctrl_gui.py`)

---

# Features

- Supports CH340 LCUS-4 compatible USB relay boards
- Automatic detection of available serial ports
- Automatic preference for CH340 devices
- Break-before-make relay switching
- User-configurable antenna labels
- Configuration stored in `config.txt`
- Settings dialog for editing antenna names
- Custom application icon
- Works both from Python source and PyInstaller executable

---

# Requirements

## Running the Python version

Python 3.10 or newer is recommended.

Required package:

```
pyserial
```

Install using:

```bash
pip install pyserial
```

Tkinter is included with standard Python installations.

---

# Running

## Windows executable

Simply run

```
relay_ctrl_gui.exe
```

No Python installation is required.

---

## Python script

Run

```bash
python relay_ctrl_gui.py
```

---

# Files

Typical directory structure:

```
relay_ctrl_gui.exe
relay_ctrl_gui.py
antenna.ico
config.txt
README.md
```

The application creates `config.txt` automatically after the first successful save of antenna labels.

---

# Configuration

The Settings window allows editing labels for all four antenna ports.

Maximum label length:

```
13 characters
```

Configuration is stored as:

```
ANT1=ENDFED 80-10m
ANT2=DBZZ 17m
ANT3=DBZZ 12m
ANT4=GP 10m
```

If `config.txt` does not exist, default labels defined in the source code are used.

---

# Using the application

## 1. Connect the relay board

Connect the CH340 USB relay board to the computer.

---

## 2. Start the application

Launch either

```
relay_ctrl_gui.exe
```

or

```
relay_ctrl_gui.py
```

---

## 3. Select the serial port

Press **Refresh** if necessary.

The software automatically prefers CH340 devices when available.

---

## 4. Connect

Press **Connect**.

If configured, the initial antenna will be selected automatically.

---

## 5. Select an antenna

Click one of the four antenna buttons.

The software performs:

1. All relays OFF
2. Break-before-make delay
3. Selected relay ON

Only one antenna can be active at any time.

---

## 6. Change antenna names

Open

```
Settings
```

Edit labels.

Press

```
Save
```

The labels are stored in

```
config.txt
```

---

# Architecture

The application consists of several logical parts.

## GUI

Tkinter user interface.

Responsible for

- main window
- settings window
- About dialog
- status display
- antenna buttons
- serial port selection

---

## Serial communication

Uses

```
pyserial
```

Implements the CH340 LCUS-4 relay protocol.

Responsibilities:

- opening COM ports
- sending relay commands
- connection management

---

## Relay control

Provides

- relay command generation
- relay state tracking
- exclusive relay selection
- break-before-make switching

---

## Configuration

Responsible for

- loading `config.txt`
- saving antenna labels
- handling default labels

The application automatically stores configuration next to:

- `relay_ctrl_gui.py` when running from Python
- `relay_ctrl_gui.exe` when running as a PyInstaller executable

---

## Resource management

Handles

- application icon
- compatibility between Python execution and PyInstaller builds

---

# Relay protocol

Supported relay board:

```
CH340 LCUS-4
```

Serial parameters:

| Parameter | Value |
|----------|-------|
| Baudrate | 9600 |
| Data bits | 8 |
| Parity | None |
| Stop bits | 1 |

---

# Safety

The application uses **break-before-make** switching.

Switching sequence:

```
Current relay OFF

↓

Delay

↓

New relay ON
```

This prevents simultaneous connection of multiple antenna ports.

---

# Building the executable

Example using PyInstaller:

```bash
pyinstaller ^
    --onefile ^
    --windowed ^
    --clean ^
    --icon=antenna.ico ^
    --add-data "antenna.ico;." ^
    relay_ctrl_gui.py
```

---

# Author

Andrzej SP5GW

HF 1x4 Antenna Selector

Version 1.0