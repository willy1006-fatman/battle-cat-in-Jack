#!/usr/bin/env python3
"""Same as run_test.sh, for Windows. Usage: python tools/run_test.py <game|a-combat|b-render|c-flow>"""
import pathlib
import shutil
import sys

root = pathlib.Path(__file__).resolve().parent.parent
target = sys.argv[1] if len(sys.argv) > 1 else "game"
out = root / "build" / target
if out.exists():
    shutil.rmtree(out)
out.mkdir(parents=True)

if target == "game":
    for f in (root / "src").glob("*.jack"):
        shutil.copy(f, out)
else:
    test_main = root / "tests" / target / "Main.jack"
    if not test_main.exists():
        sys.exit("unknown test: " + target)
    for f in (root / "src").glob("*.jack"):
        if f.name != "Main.jack":
            shutil.copy(f, out)
    shutil.copy(test_main, out / "Main.jack")

print("Prepared", out)
print("Next: compile that folder with the nand2tetris JackCompiler, then load it in the VM Emulator.")
