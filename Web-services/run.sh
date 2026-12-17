#!/usr/bin/env bash

cd "$(dirname "$0")" || exit 1

python3 -m http.server 3000 --bind 127.0.0.1