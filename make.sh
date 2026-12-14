#!/bin/bash
set -eu
cd "$(dirname "$0")"
mkdir -p build runs output
c++ -std=c++17 -Wall -Wextra -O3 -fPIC -shared bridge.cpp render.cpp -o build/hand.so
