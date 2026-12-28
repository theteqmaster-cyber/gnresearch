#!/usr/bin/env bash
cd "$(dirname "$0")/.."
exec python3 viewer/serve_studio.py
