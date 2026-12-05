#!/usr/bin/env python3
"""Run catalogued, isolated reproduction checks.

The catalog is deliberately data-only: commands are supplied as argv arrays and
are never passed through a shell.  A failed check does not prevent later checks
from running, and every run writes a fresh machine-readable record.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import time
from datetime import datetime, timezone
from typing import Any

SCRIPT = Path(__file__).resolve()
CONTINUATION = SCRIPT.parents[1]
PHASE1 = CONTINUATION.parent
REPO = PHASE1.parents[2]
DEFAULT_CATALOG = SCRIPT.with_name("reproduction_checks.json")


def utc() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def rel(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(REPO.resolve()))
    except ValueError:
        return str(path.resolve())


def git_info(path: Path) -> dict[str, Any]:
    try:
        root = subprocess.check_output(["git", "-C", str(path), "rev-parse", "--show-toplevel"], text=True, stderr=subprocess.DEVNULL).strip()
        commit = subprocess.check_output(["git", "-C", root, "rev-parse", "HEAD"], text=True, stderr=subprocess.DEVNULL).strip()
        return {"root": root, "commit": commit}
    except (OSError, subprocess.CalledProcessError):
        return {}


def expand(value: str, env: dict[str, str], scratch: Path) -> str:
    mapping = {"@root@": str(REPO), "@portfolio@": str(CONTINUATION), "@python@": sys.executable, "@scratch@": str(scratch)}
    for key, replacement in mapping.items():
        value = value.replace(key, replacement)
    for name in re.findall(r"@([A-Z][A-Z0-9_]*)@", value):
        marker = f"@{name}@"
        if marker in value:
            if name not in env:
                raise KeyError(name)
            value = value.replace(marker, env[name])
    return value


def expand_obj(value: Any, env: dict[str, str], scratch: Path) -> Any:
    if isinstance(value, str):
        return expand(value, env, scratch)
    if isinstance(value, list):
        return [expand_obj(item, env, scratch) for item in value]
    if isinstance(value, dict):
        return {key: expand_obj(item, env, scratch) for key, item in value.items()}
    return value


def terminate(proc: subprocess.Popen[bytes]) -> None:
    try:
        os.killpg(proc.pid, signal.SIGTERM)
        proc.wait(timeout=3)
    except (ProcessLookupError, subprocess.TimeoutExpired):
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        proc.wait()


def tracked_clean(path: Path) -> tuple[bool, str]:
    try:
        result = subprocess.run(["git", "-C", str(path), "status", "--porcelain", "--untracked-files=no"], text=True, capture_output=True, check=False)
        return result.returncode == 0 and not result.stdout, result.stdout.strip()
    except OSError as exc:
        return False, str(exc)


def select(cases: list[dict[str, Any]], groups: list[str], ids: list[str]) -> list[dict[str, Any]]:
    if not groups and not ids:
        return cases
    wanted = set(ids)
    return [case for case in cases if case.get("id") in wanted or case.get("group") in set(groups)]


def run_case(case: dict[str, Any], run_root: Path, base_env: dict[str, str]) -> dict[str, Any]:
    case_id = str(case.get("id", "case"))
    case_dir = run_root / case_id
    case_dir.mkdir(parents=True, exist_ok=False)
    scratch = case_dir / "scratch"
    scratch.mkdir()
    started = utc()
    result: dict[str, Any] = {"id": case_id, "group": case.get("group"), "start_utc": started, "status": "BLOCKED",
                              "argv": case.get("argv", []), "timeout": case.get("timeout"),
                              "expected_exit": case.get("expected_exit", 0)}
    stdout_path, stderr_path = case_dir / "stdout.log", case_dir / "stderr.log"
    try:
        expanded_env = {str(k): expand(str(v), base_env, scratch) for k, v in case.get("env", {}).items()}
        env = dict(base_env)
        env.update(expanded_env)
        expanded = expand_obj({**case, "env": expanded_env}, env, scratch)
        result["case"] = expanded
        for source in expanded.get("copy_to_scratch", []):
            src = Path(source)
            if not src.is_absolute():
                src = REPO / src
            if not src.exists():
                raise FileNotFoundError(str(src))
            target = scratch / src.name
            if src.is_dir():
                shutil.copytree(src, target)
            else:
                shutil.copy2(src, target)
        for source in expanded.get("pinned_checkouts", []):
            checkout = Path(source["path"])
            expected = source["commit"]
            actual = git_info(checkout).get("commit")
            clean, detail = tracked_clean(checkout)
            if actual != expected or not clean:
                raise RuntimeError(f"pinned checkout mismatch: {checkout} head={actual!r} clean={clean} {detail}")
        cwd = Path(expanded.get("cwd", str(REPO)))
        if not cwd.is_absolute():
            cwd = REPO / cwd
        if not cwd.is_dir():
            raise FileNotFoundError(str(cwd))
        argv = [str(item) for item in expanded["argv"]]
        result["argv"] = argv
        result["cwd"] = rel(cwd) if cwd.is_relative_to(REPO) else str(cwd)
        result["scratch"] = rel(scratch)
        result["input_hashes"] = {}
        for item in expanded.get("inputs", []):
            path = Path(item)
            if not path.is_absolute():
                path = REPO / path
            if not path.is_file():
                raise FileNotFoundError(str(path))
            result["input_hashes"][rel(path)] = digest(path)
        for key in ("source", "model", "config"):
            value = expanded.get(key)
            if value:
                path = Path(value)
                if not path.is_absolute():
                    path = REPO / path
                if path.is_file():
                    result[f"{key}_sha256"] = digest(path)
        result["git"] = git_info(cwd)
        expected_jar = None
        references_tla_jar = "TLA_JAR" in json.dumps(case, sort_keys=True)
        if references_tla_jar:
            if "TLA_JAR" not in env:
                raise KeyError("TLA_JAR")
            jar = Path(env["TLA_JAR"])
            if jar.is_file():
                result["tla_jar_sha256"] = digest(jar)
                manifest = CONTINUATION / "environment.json"
                try:
                    expected_jar = json.loads(manifest.read_text())["tools"]["tlc"]["sha256"]
                except (OSError, KeyError, TypeError, json.JSONDecodeError):
                    expected_jar = None
                if not expected_jar:
                    raise RuntimeError("environment.json has no TLA_JAR sha256")
                if result["tla_jar_sha256"] != expected_jar:
                    raise RuntimeError("TLA_JAR sha256 does not match environment.json")
            else:
                raise FileNotFoundError(str(jar))
        timeout = float(expanded.get("timeout", 900))
        if timeout <= 0:
            raise ValueError("timeout must be positive")
        child_env = env.copy()
        child_env["PYTHONUNBUFFERED"] = "1"
        with stdout_path.open("wb") as out, stderr_path.open("wb") as err:
            proc = subprocess.Popen(argv, cwd=str(cwd), env=child_env, stdout=out, stderr=err, start_new_session=True)
            try:
                proc.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                terminate(proc)
                result["status"] = "TIMEOUT"
                result["exit"] = None
                return result
        result["exit"] = int(proc.returncode)
        result["expected_exit"] = int(expanded.get("expected_exit", 0))
        combined = stdout_path.read_bytes() + stderr_path.read_bytes()
        text = combined.decode("utf-8", errors="replace")
        matches = {pattern: bool(re.search(pattern, text, re.MULTILINE)) for pattern in expanded.get("require", [])}
        forbids = {pattern: bool(re.search(pattern, text, re.MULTILINE)) for pattern in expanded.get("forbid", [])}
        result["require_matches"], result["forbid_matches"] = matches, forbids
        exact = expanded.get("stdout_equal_file")
        exact_ok = True
        if exact:
            expected = Path(exact)
            if not expected.is_absolute():
                expected = REPO / expected
            exact_ok = stdout_path.read_bytes() == expected.read_bytes()
        result["stdout_equal"] = exact_ok
        result["status"] = "PASS" if proc.returncode == result["expected_exit"] and all(matches.values()) and not any(forbids.values()) and exact_ok else "FAIL"
    except KeyError as exc:
        result["status"] = "BLOCKED"
        result["reason"] = f"missing environment variable: {exc.args[0]}"
    except (OSError, ValueError, RuntimeError, json.JSONDecodeError) as exc:
        result["status"] = "BLOCKED"
        result["reason"] = str(exc)
    finally:
        if result.get("status") == "BLOCKED":
            stdout_path.touch()
            stderr_path.write_text(result.get("reason", "blocked") + "\n")
        result["end_utc"] = utc()
        result["stdout"] = rel(stdout_path)
        result["stderr"] = rel(stderr_path)
        (case_dir / "metadata.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog", type=Path, default=DEFAULT_CATALOG)
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--group", action="append", default=[])
    parser.add_argument("--case", action="append", dest="cases", default=[])
    args = parser.parse_args(argv)
    catalog_path = args.catalog.expanduser().resolve()
    try:
        catalog = json.loads(catalog_path.read_text())
        cases = catalog["cases"] if isinstance(catalog, dict) else catalog
        if not isinstance(cases, list):
            raise ValueError("catalog cases must be a list")
    except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
        parser.error(f"cannot read catalog: {exc}")
    if args.list:
        for case in cases:
            print(f"{case.get('id')}\t{case.get('group', '')}")
        return 0
    if args.all and (args.group or args.cases):
        parser.error("--all cannot be combined with --group or --case")
    if not args.all and not (args.group or args.cases):
        parser.error("select checks with --all, --group, or --case")
    ids = [str(case.get("id")) for case in cases]
    if len(ids) != len(set(ids)) or any(not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", item) for item in ids):
        parser.error("catalog case ids must be unique and path-safe")
    unknown = set(args.cases) - set(ids)
    groups = {str(case.get("group")) for case in cases}
    unknown_groups = set(args.group) - groups
    if unknown or unknown_groups:
        parser.error("unknown case/group selector: " + ", ".join(sorted(unknown | unknown_groups)))
    if not args.output:
        parser.error("--output is required unless --list is used")
    chosen = cases if args.all else select(cases, args.group, args.cases)
    if not chosen:
        parser.error("no cases selected")
    output = args.output.expanduser().resolve()
    output.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    run_root = output / stamp
    run_root.mkdir()
    base_env = dict(os.environ)
    records = []
    for case in chosen:
        record = run_case(case, run_root, base_env)
        records.append(record)
        print(f"{record['id']}: {record['status']}", flush=True)
    summary = {"catalog": rel(catalog_path), "start_utc": records[0]["start_utc"], "end_utc": utc(), "results": records}
    (run_root / "results.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    print(f"run: {run_root}", flush=True)
    return 0 if all(item["status"] == "PASS" for item in records) else 1


if __name__ == "__main__":
    raise SystemExit(main())
