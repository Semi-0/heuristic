#!/usr/bin/env bash
set -euo pipefail
exec bash "$(dirname "$0")/interpreter.sh" -m observatory.swe.bridge "$@"
