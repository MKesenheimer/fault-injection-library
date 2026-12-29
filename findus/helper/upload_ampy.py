#!/usr/bin/env python3
# Copyright (C) 2024 Dr. Matthias Kesenheimer - All Rights Reserved.
# This file is based on TAoFI-FaultLib which is released under the GPL3 license.
# Go to https://github.com/raelize/TAoFI-FaultLib/LICENSE for full license details.
#
# You should have received a copy of the GPL3 license with this file.
# If not, please write to: info@faultyhardware.de.

import argparse
import subprocess
import os
import sys


def run(command: list[str], capture: bool = False) -> bytes:
    """Run an ampy command and stop if it fails."""
    try:
        if capture:
            return subprocess.check_output(command, stderr=subprocess.STDOUT)
        subprocess.check_call(command)
        return b""
    except subprocess.CalledProcessError as exc:
        if exc.output:
            output = exc.output.decode(errors="replace")
            print(output, end="" if output.endswith("\n") else "\n")
        print(f"[-] Command failed with exit code {exc.returncode}: {' '.join(command)}")
        sys.exit(exc.returncode or 1)
    except OSError as exc:
        print(f"[-] Could not execute {' '.join(command)}: {exc}")
        sys.exit(1)


def upload(file: str, port: str):
    ret = run(["ampy", "-p", port, "ls"], capture=True)
    filename = os.path.basename(file)
    if filename.encode() in ret:
        print(f"[+] Deleting {filename}...")
        run(["ampy", "-p", port, "rm", filename])

    # upload the new script
    print(f"[+] Uploading {file}...")
    run(["ampy", "-p", port, "put", file])


def reset(port: str):
    # resetting
    print("[+] Resetting Raspberry Pi Pico...")
    try:
        subprocess.check_call(["ampy", "-p", port, "reset"])
    except subprocess.CalledProcessError as exc:
        # The board can disconnect before ampy receives its final response.
        print(f"[*] ampy reset returned {exc.returncode}; continuing if the Pico disconnected")
    except OSError as exc:
        print(f"[-] Could not execute ampy reset: {exc}")
        sys.exit(1)


def main(argv=sys.argv):
    parser = argparse.ArgumentParser(
        description="Upload a micro python script to the Raspberry Pi Pico."
    )
    parser.add_argument("--port", help="/dev/tty* of the Raspberry Pi Pico", required=True, default='/dev/ttyACM1')
    parser.add_argument("--delete-all", help="Delete all files from the Raspberry Pi Pico", required=False, action='store_true')
    parser.add_argument("--delete", help="Delete the file from the Raspberry Pi Pico", required=False, default=None)
    parser.add_argument("--file", help="File to upload to the Raspberry Pi Pico", required=False, default=None)
    parser.add_argument("--files", nargs='+', help="Files to upload to the Raspberry Pi Pico", required=False, default=None)
    args = parser.parse_args()

    # reset before tasks to have a well defined state
    reset(args.port)

    ret = run(["ampy", "-p", args.port, "ls"], capture=True)
    if args.delete_all:
        print("[+] Deleting all files...")
        for filename in ret.decode().split():
            run(["ampy", "-p", args.port, "rm", filename[1:]])

    if args.delete:
        filename = os.path.basename(args.delete)
        if filename.encode() in ret:
            print(f"[+] Deleting {filename}...")
            run(["ampy", "-p", args.port, "rm", filename])

    if args.file is not None:
        upload(args.file, args.port)
        reset(args.port)

    if args.files is not None:
        for f in args.files:
            upload(f, args.port)
        reset(args.port)

    # what is on the Raspberry Pi Pico?
    print("[+] Content of the Raspberry Pi Pico:")
    run(["ampy", "-p", args.port, "ls"])


if __name__ == "__main__":
    main()
