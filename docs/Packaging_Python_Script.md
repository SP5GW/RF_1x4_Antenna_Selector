# Creating an Executable for HF 1x4 Antenna Selector

This document describes how to package the Python Tkinter application into a standalone executable using **PyInstaller**.

The application uses:

* Python
* Tkinter
* pyserial
* PyInstaller

The executable should be built separately on each operating system.

## Important Notes

Build the executable on the same operating system where it will be used:

* Build Windows `.exe` on Windows
* Build Linux executable on Linux

The executable does **not** install USB serial drivers.
The target computer still needs the correct driver for the USB serial relay board, for example the CH340 driver on Windows.

## Recommended File Name

Save the Python source code as:

```text
antenna_selector.py
```

## Install Required Python Packages

### Windows

Open PowerShell or Command Prompt in the folder containing `antenna_selector.py`.

Install the required packages:

```powershell
python -m pip install pyserial
python -m pip install pyinstaller
```

Alternatively, if your system uses the Python launcher:

```powershell
py -m pip install pyserial
py -m pip install pyinstaller
```

### Linux

Open a terminal in the folder containing `antenna_selector.py`.

Install the required packages:

```bash
python3 -m pip install pyserial
python3 -m pip install pyinstaller
```

## Build Windows Executable

Run this command on Windows:

```powershell
python -m PyInstaller --onefile --windowed --name "HF_1x4_Antenna_Selector" antenna_selector.py
```

or, using the Python launcher:

```powershell
py -m PyInstaller --onefile --windowed --name "HF_1x4_Antenna_Selector" antenna_selector.py
```

After the build completes, the executable will be located here:

```text
dist\HF_1x4_Antenna_Selector.exe
```

You can copy this `.exe` file to another Windows computer.

## Build Linux Executable

Run this command on Linux:

```bash
python3 -m PyInstaller --onefile --windowed --name "HF_1x4_Antenna_Selector" antenna_selector.py
```

After the build completes, the executable will be located here:

```text
dist/HF_1x4_Antenna_Selector
```

If needed, make it executable:

```bash
chmod +x dist/HF_1x4_Antenna_Selector
```

Run it with:

```bash
./dist/HF_1x4_Antenna_Selector
```

## Debug Build

If the one-file executable does not start correctly, first build in folder mode:

### Windows

```powershell
python -m PyInstaller --windowed --name "HF_1x4_Antenna_Selector" antenna_selector.py
```

### Linux

```bash
python3 -m PyInstaller --windowed --name "HF_1x4_Antenna_Selector" antenna_selector.py
```

This creates a folder inside `dist`. Folder mode is easier to debug than one-file mode.

## Console Debug Build

If the program does not start and no error message is visible, build without `--windowed`.

### Windows

```powershell
python -m PyInstaller --onefile --name "HF_1x4_Antenna_Selector" antenna_selector.py
```

### Linux

```bash
python3 -m PyInstaller --onefile --name "HF_1x4_Antenna_Selector" antenna_selector.py
```

Then run the executable from a terminal or PowerShell window to see error messages.

## Clean Rebuild

If you want to remove previous build files before rebuilding, delete these folders and files:

```text
build
dist
HF_1x4_Antenna_Selector.spec
```

Then run the PyInstaller command again.

## Typical Final Windows Build Command

```powershell
python -m PyInstaller --onefile --windowed --name "HF_1x4_Antenna_Selector" antenna_selector.py
```

## Typical Final Linux Build Command

```bash
python3 -m PyInstaller --onefile --windowed --name "HF_1x4_Antenna_Selector" antenna_selector.py
```

## USB Serial Permissions on Linux

On Linux, the user may need permission to access `/dev/ttyUSB0` or similar serial ports.

Add the user to the `dialout` group:

```bash
sudo usermod -a -G dialout $USER
```

Then log out and log back in.

Check available serial ports with:

```bash
ls /dev/ttyUSB*
```

or:

```bash
ls /dev/ttyACM*
```

## Summary

For Windows:

```powershell
python -m pip install pyserial pyinstaller
python -m PyInstaller --onefile --windowed --name "HF_1x4_Antenna_Selector" antenna_selector.py
for option with icon
pyinstaller --onefile --windowed --icon=antenna.ico --add-data "antenna.ico;." relay_ctrl_gui_with_icon.py
```



Output:

```text
dist\HF_1x4_Antenna_Selector.exe
```

if new icon does not show on exe file refresh windows icon cash:
python -c "import ctypes; s=ctypes.OleDLL('shell32'); s.SHChangeNotify(0x08000000,0x0000,None,None)"

For Linux:

```bash
python3 -m pip install pyserial pyinstaller
python3 -m PyInstaller --onefile --windowed --name "HF_1x4_Antenna_Selector" antenna_selector.py
```

Output:

```text
dist/HF_1x4_Antenna_Selector
```
