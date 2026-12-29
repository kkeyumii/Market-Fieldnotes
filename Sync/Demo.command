#!/bin/zsh
cd -- "$(dirname "$0")" || exit 1
python3 -B fieldnotes.py demo || read -r '?Press Return to close.'
