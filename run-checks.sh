#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
./make.sh
./py check.py
./py validate.py
./py tendons.py
./py micro.py
./py surface.py
./py audit.py
./py webbuild.py
node webtest.cjs
