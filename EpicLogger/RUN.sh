#!/bin/bash
cd "$(dirname "$0")"

if [ ! -f venv/bin/python3 ]; then
    echo "Hittar ingen venv. Skapar en..."
    python3 -m venv venv
    venv/bin/python3 -m pip install --upgrade pip > /dev/null
    venv/bin/python3 -m pip install pynput
fi

venv/bin/python3 Epic.py