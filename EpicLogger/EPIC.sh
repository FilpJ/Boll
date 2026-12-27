#!/bin/bash

# ANSI color codes
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[0;33m'
ORANGE='\033[38;5;208m'
BLUE='\033[0;34m'
MAGENTA='\033[0;35m'
CYAN='\033[0;36m'
WHITE='\033[0;37m'
RESET='\033[0m'

cd "$(dirname "$0")"

#echo "=== Keyboard Tester: preparing environment ==="
printf '%b\n' "${CYAN}=== Keyboard Tester: preparing environment ===${RESET}"

# 1. Check if Python 3 exists at all
if ! command -v python3 &> /dev/null; then
	printf '%b\n' "${ORANGE}Python 3 not found. Attempting to install...${RESET}"
    if command -v apt &> /dev/null; then
        sudo apt update
        sudo apt install -y python3 python3-venv python3-pip
    else
		printf '%b\n' "${RED}Could not install Python automatically on this system.${RESET}"
		printf '%b\n' "${RED}Please install Python 3 manually and run this script again.${RESET}"
        exit 1
    fi
fi

# 2. Check if the venv module works (often missing even if python3 exists, e.g. Mint/Ubuntu)
if ! python3 -m venv --help &> /dev/null; then
	printf '%b\n' "${ORANGE}python3-venv is missing. Installing...${RESET}"
    if command -v apt &> /dev/null; then
        sudo apt update
        sudo apt install -y python3-venv python3-pip
    else
		printf '%b\n' "${RED}Could not install python3-venv automatically on this system.${RESET}"
        exit 1
    fi
fi

# 3. Create venv if it doesn't already exist
if [ ! -f venv/bin/python3 ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# 4. Install/update dependencies
printf '%b\n' "${ORANGE}Installing/updating dependencies...${RESET}"

venv/bin/python3 -m pip install --upgrade pip --quiet
venv/bin/python3 -m pip install pynput --quiet

# 5. Run the script
printf '%b\n' "${YELLOW}=== Starting keyboard tester ===${RESET}"
venv/bin/python3 Epic.py "$@"