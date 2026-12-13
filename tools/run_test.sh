#!/usr/bin/env bash
# Usage: tools/run_test.sh <game|a-combat|b-render|c-flow>
# Copies the right .jack files into build/<name>/ so the folder can be compiled and loaded in the VM Emulator.
set -e
cd "$(dirname "$0")/.."
target="${1:-game}"
out="build/$target"
rm -rf "$out"
mkdir -p "$out"
if [ "$target" = "game" ]; then
  cp src/*.jack "$out/"
else
  if [ ! -f "tests/$target/Main.jack" ]; then
    echo "unknown test: $target"
    exit 1
  fi
  for f in src/*.jack; do
    if [ "$(basename "$f")" != "Main.jack" ]; then
      cp "$f" "$out/"
    fi
  done
  cp "tests/$target/Main.jack" "$out/Main.jack"
fi
echo "Prepared $out"
echo "Next: compile that folder with the nand2tetris JackCompiler, then load it in the VM Emulator."
