#!/usr/bin/env python3
"""Write generated/wayland/: the Wayland protocols SDL's driver speaks, as C.

SDL brings them as XML (wayland-protocols/) and its own build runs wayland-scanner over each. mcpp's package of SDL,
compat.sdl3, is a descriptor and has no build step, so what the scanner writes is kept here, as it writes it:

    wayland-scanner private-code  <name>.xml <name>-protocol.c
    wayland-scanner client-header <name>.xml <name>-client-protocol.h

The scanner says of wayland.xml that it does not fit its DTD: it is of a later Wayland, whose attributes `frozen` and
`deprecated-since` this scanner does not know and does not need.

compat.sdl3-wayland compiles these files from a release archive of this repository (compat.sdl3's feature `wayland`).

    gen_wayland.py [--scanner <wayland-scanner>]            write them
    gen_wayland.py [--scanner <wayland-scanner>] --check    write nothing; a difference fails
"""
from __future__ import annotations

import argparse
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from inventory import fetch  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'generated/wayland'
SCANNER = '1.23.1'  # xlings install xim:wayland@1.23.1; each file names it


def written(scanner: str) -> dict[str, bytes]:
    """What the scanner writes, by file name."""
    said = subprocess.run([scanner, '--version'], capture_output=True, text=True, check=True)
    version = (said.stdout + said.stderr).split()[-1]
    if version != SCANNER:
        sys.exit(f'{scanner} is {version}; these files are of wayland-scanner {SCANNER}')
    with tempfile.TemporaryDirectory() as made:
        for xml in sorted((fetch(ROOT) / 'wayland-protocols').glob('*.xml')):
            for mode, name in (('private-code', f'{xml.stem}-protocol.c'), ('client-header', f'{xml.stem}-client-protocol.h')):
                subprocess.run([scanner, mode, xml, Path(made) / name], check=True)
        return {p.name: p.read_bytes() for p in Path(made).iterdir()}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--scanner', default='wayland-scanner')
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    new = written(args.scanner)
    old = {p.name: p.read_bytes() for p in OUT.glob('*.[ch]')}
    differ = sorted(name for name in new.keys() | old.keys() if new.get(name) != old.get(name))
    if args.check:
        for name in differ:
            print(f'generated/wayland/{name}: not what tools/gen_wayland.py writes', file=sys.stderr)
    else:
        OUT.mkdir(parents=True, exist_ok=True)
        for name in differ:
            (OUT / name).write_bytes(new[name]) if name in new else (OUT / name).unlink()
    print(f'{len(new)} files of {len(new) // 2} protocols, {len(differ)} {"differ" if args.check else "written"}')
    return 1 if args.check and differ else 0


if __name__ == '__main__':
    sys.exit(main())
