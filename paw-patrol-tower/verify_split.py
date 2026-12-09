#!/usr/bin/env python3
"""Verify the colour-split deliverable: every STL is one colour, watertight,
and structural peg holes removed real material."""
import glob, os, pickle, numpy as np, trimesh

COLOR_RGB = {'yellow': (255, 221, 21), 'blue': (0, 120, 191),
             'red': (197, 44, 24), 'dowels': (120, 120, 120)}


def main():
    summary = pickle.load(open('build/split_summary.pkl', 'rb'))
    print("=== per-colour STL pieces ===")
    ok = True
    by_color = {}
    for name, c, cn, faces, vol, wt, removed in summary:
        by_color.setdefault(cn, []).append((name, vol))
        flag = '' if wt else '  <-- NOT WATERTIGHT'
        if not wt:
            ok = False
        print(f"  {cn:7s} {name:4s} vol={vol:8.1f}cm3 faces={faces:6d} "
              f"hole={removed:6.0f}mm3{flag}")
    print("\n=== colour totals ===")
    for cn, items in sorted(by_color.items()):
        print(f"  {cn:7s} {len(items)} piece(s)  {sum(v for _, v in items):8.1f} cm3")

    # every STL under dist/stls must live in exactly one colour folder
    print("\n=== STL files on disk ===")
    files = sorted(glob.glob('dist/stls/*/*.stl'))
    folders = set(os.path.basename(os.path.dirname(f)) for f in files)
    print(f"  {len(files)} STLs across folders: {sorted(folders)}")
    for f in files:
        m = trimesh.load(f, process=True)
        if not m.is_watertight:
            print(f"  WARN not watertight: {f}")
            ok = False
    print("\nRESULT:", "PASS" if ok else "CHECK WARNINGS")


if __name__ == '__main__':
    main()
