#!/usr/bin/env bash
set -e
. venv/bin/activate
export PYTHONPATH=src
python3 src/main_tri_multi.py
