#!/bin/bash
cd "$(dirname "$0")"

echo "=== Keyboard Tester: preparing environment ==="

# 1. Check if Python 3 exists at all
if ! command -v python3 &> /dev/null; then
    echo "Python 3 not found. Attempting to install..."
    if command -v apt &> /dev/null; then
        sudo apt update
        sudo apt install -y python3 python3-venv python3-pip
    else
        echo "Could not install Python automatically on this system."
        echo "Please install Python 3 manually and run this script again."
        exit 1
    fi
fi

# 2. Check if the venv module works (often missing even if python3 exists, e.g. Mint/Ubuntu)
if ! python3 -m venv --help &> /dev/null; then
    echo "python3-venv is missing. Installing..."
    if command -v apt &> /dev/null; then
        sudo apt update
        sudo apt install -y python3-venv python3-pip
    else
        echo "Could not install python3-venv automatically on this system."
        exit 1
    fi
fi

# 3. Create venv if it doesn't already exist
if [ ! -f venv/bin/python3 ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# 4. Install/update dependencies
echo "Installing dependencies..."
venv/bin/python3 -m pip install --upgrade pip --quiet
venv/bin/python3 -m pip install pynput --quiet

# 5. Run the script
echo "=== Starting keyboard tester ==="
venv/bin/python3 Epic.py "$@"