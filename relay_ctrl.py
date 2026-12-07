#!/usr/bin/env python3


#
# install pyserial module
#
# windows: py -m pip install pyserial
# linux: python3 -m pip install pyserial
#


# 
# usage: relay_ctrl.py [-h] [--list] [--port PORT] [--relay {1,2,3,4}] [--state {on,off}] [--all {on,off}]
#
# options:
#  -h, --help         show this help message and exit
#  --list             List available serial ports
#  --port PORT        Serial port, for example COM3 on Windows or /dev/ttyUSB0 on Linux
#  --relay {1,2,3,4}  Relay number: 1, 2, 3, or 4
#  --state {on,off}   Relay state: on or off
#  --all {on,off}     Switch all relays on or off
#
# examples:
# 
# relay_ctrl.py --port COM5 --relay 1 --state on
# python .\relay_ctrl.py --port COM5 --all off
#
#
# It is not possible to read realy state in the reliable way...
#


import argparse
import time
import serial
import serial.tools.list_ports


BAUDRATE = 9600


def list_ports():
    """Show available serial ports."""
    ports = serial.tools.list_ports.comports()
    if not ports:
        print("No serial ports found.")
        return

    for p in ports:
        print(f"{p.device} - {p.description}")


def relay_command(relay: int, state: int) -> bytes:
    """
    Build command for common CH340 USB relay boards.

    relay: 1..4
    state: 1 = ON, 0 = OFF

    Format:
        0xA0, relay, state, checksum

    checksum = low byte of 0xA0 + relay + state


    CH340/LCUS - control words

    Relay 1 ON   A0 01 01 A2
    Relay 2 ON   A0 02 01 A3
    Relay 3 ON   A0 03 01 A4
    Relay 4 ON   A0 04 01 A5

    Relay 1 OFF  A0 01 00 A1
    Relay 2 OFF  A0 02 00 A2
    Relay 3 OFF  A0 03 00 A3
    Relay 4 OFF  A0 04 00 A4

    """
    if relay < 1 or relay > 4:
        raise ValueError("Relay number must be 1, 2, 3, or 4")

    if state not in (0, 1):
        raise ValueError("State must be 0 for OFF or 1 for ON")

    checksum = (0xA0 + relay + state) & 0xFF
    return bytes([0xA0, relay, state, checksum])


def set_relay(port: str, relay: int, state: int):
    """Open serial port and switch relay ON/OFF."""
    cmd = relay_command(relay, state)

    with serial.Serial(port, BAUDRATE, timeout=1) as ser:
        ser.write(cmd)
        ser.flush()
        time.sleep(0.1)

    print(f"Relay {relay} {'ON' if state else 'OFF'}")


def set_all(port: str, state: int):
    """Switch all 4 relays ON/OFF using one serial connection."""
    with serial.Serial(port, BAUDRATE, timeout=1) as ser:
        for relay in range(1, 5):
            cmd = relay_command(relay, state)
            ser.write(cmd)
            ser.flush()
            time.sleep(0.1)

    print(f"All relays {'ON' if state else 'OFF'}")

def main():
    parser = argparse.ArgumentParser(
        description="Simple CH340 USB serial 4-relay controller"
    )

    parser.add_argument(
        "--list",
        action="store_true",
        help="List available serial ports"
    )

    parser.add_argument(
        "--port",
        help="Serial port, for example COM3 on Windows or /dev/ttyUSB0 on Linux"
    )

    parser.add_argument(
        "--relay",
        type=int,
        choices=[1, 2, 3, 4],
        help="Relay number: 1, 2, 3, or 4"
    )

    parser.add_argument(
        "--state",
        choices=["on", "off"],
        help="Relay state: on or off"
    )

    parser.add_argument(
        "--all",
        choices=["on", "off"],
        help="Switch all relays on or off"
    )

    args = parser.parse_args()

    if args.list:
        list_ports()
        return

    if not args.port:
        parser.error("You must provide --port, or use --list to find ports.")

    if args.all:
        set_all(args.port, 1 if args.all == "on" else 0)
        return

    if args.relay is None or args.state is None:
        parser.error("Use --relay N --state on/off, or use --all on/off.")

    set_relay(args.port, args.relay, 1 if args.state == "on" else 0)


if __name__ == "__main__":
    main()