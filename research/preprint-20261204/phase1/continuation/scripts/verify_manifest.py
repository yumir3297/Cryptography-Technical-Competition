#!/usr/bin/env python3
"""Verify a SHA256 manifest and file references in RESULTS.json."""
import hashlib, json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
HEX = re.compile(r"[0-9a-fA-F]{64}\Z")
errors = []
def resolve(value, label):
    if not isinstance(value, str) or not value:
        errors.append(f"{label}: expected non-empty path"); return None
    path = (ROOT / value).resolve()
    if not path.is_relative_to(ROOT):
        errors.append(f"{label}: path escapes portfolio root: {value}"); return None
    if not path.is_file():
        errors.append(f"{label}: file not found: {value}"); return None
    return path
def check(path, expected, label):
    if not isinstance(expected, str) or not HEX.fullmatch(expected):
        errors.append(f"{label}: invalid SHA256"); return
    if path:
        h = hashlib.sha256()
        with path.open('rb') as f:
            for block in iter(lambda: f.read(1048576), b''): h.update(block)
        if h.hexdigest() != expected.lower(): errors.append(f"{label}: SHA256 mismatch")
def walk(obj, label="RESULTS"):
    if isinstance(obj, dict):
        for key, value in obj.items():
            if key == "evidence_paths" and isinstance(value, list):
                for i, item in enumerate(value): resolve(item, f"{label}.{key}[{i}]")
            elif key == "model_path":
                p = resolve(value, f"{label}.model_path")
                if "model_sha256" in obj: check(p, obj["model_sha256"], f"{label}.model_sha256")
            elif key == "environment_manifest": resolve(value, f"{label}.{key}")
            walk(value, f"{label}.{key}")
    elif isinstance(obj, list):
        for i, value in enumerate(obj): walk(value, f"{label}[{i}]")
def main():
    seen = set()
    for n, line in enumerate((ROOT / "MANIFEST.sha256").read_text().splitlines(), 1):
        if not line.strip(): continue
        parts = line.split(None, 1)
        if len(parts) != 2 or not HEX.fullmatch(parts[0]): errors.append(f"MANIFEST.sha256:{n}: malformed entry"); continue
        rel = parts[1].lstrip("* ")
        if rel in seen: errors.append(f"MANIFEST.sha256:{n}: duplicate path: {rel}"); continue
        seen.add(rel); p = resolve(rel, f"MANIFEST.sha256:{n}"); check(p, parts[0], f"MANIFEST.sha256:{n} ({rel})")
    walk(json.loads((ROOT / "RESULTS.json").read_text()))
    for e in errors: print(f"ERROR: {e}", file=sys.stderr)
    if errors: print(f"FAILED: {len(errors)} issue(s)", file=sys.stderr); return 1
    print(f"OK: verified {len(seen)} manifest entries and RESULTS references"); return 0
if __name__ == "__main__": sys.exit(main())
