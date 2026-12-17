#!/usr/bin/env python3
"""Emit a Kconfig fragment enabling every FinaSU kernel capability.

FinaSU's built-in features live in `kernel/Kconfig`.  Most feature objects
are compiled unconditionally by `kernel/Kbuild`; capability switches are the
`config KSU*` symbols.  The FinaSU build auto-discovers these options on every
build so a new FinaSU release that adds a capability switch is enabled without
hand-editing `config/hummer_finasu.config`.

Only known debug / incompatible switches stay disabled:
  - KSU_HOOK_TRACEPOINT: the build uses the SUSFS Inline backend
  - KSU_DEBUG, KSU_DISABLE_MANAGER, KSU_DISABLE_POLICY: debug/disable options
  - KSU_X86_PATCH_SYSCALL_DISPATCHER: x86_64 only
  - any future *_DEBUG* or KSU_DISABLE_* option

Usage:
  finasu_capabilities.py --kconfig FinaSU/kernel/Kconfig [--out FILE]
  finasu_capabilities.py --kconfig FinaSU/kernel/Kconfig --assert-config .config
"""

from __future__ import annotations

import argparse
import re
import sys

CONFIG_RE = re.compile(r"^\s*(?:menuconfig|config)\s+(KSU(?:_[A-Z0-9_]+)?)\s*$")
DISABLED = {
    "KSU_HOOK_TRACEPOINT",
    "KSU_DEBUG",
    "KSU_DISABLE_MANAGER",
    "KSU_DISABLE_POLICY",
    "KSU_X86_PATCH_SYSCALL_DISPATCHER",
}
REQUIRED = {
    "KSU",
    "KSU_HOOK_SUSFS_INLINE",
    "KSU_DYNAMIC_MANAGER",
    "KSU_SUSFS",
}


def parse_kconfig(path: str) -> list[str]:
    symbols: list[str] = []
    seen: set[str] = set()
    with open(path, encoding="utf-8", errors="replace") as handle:
        for line in handle:
            match = CONFIG_RE.match(line)
            if not match:
                continue
            sym = match.group(1)
            if sym in seen:
                continue
            seen.add(sym)
            symbols.append(sym)
    missing = sorted(REQUIRED - seen)
    if missing:
        raise SystemExit(
            f"FinaSU Kconfig {path} is missing expected symbols: {', '.join(missing)}"
        )
    return symbols


def is_disabled(sym: str) -> bool:
    if sym in DISABLED:
        return True
    if sym.startswith("KSU_DISABLE_"):
        return True
    if re.search(r"(?:^|_)DEBUG(?:$|_)", sym):
        return True
    return False


def fragment_lines(symbols: list[str]) -> list[str]:
    lines = [
        "# Auto-generated from FinaSU kernel/Kconfig: every capability switch on.",
        f"# {len(symbols)} KSU* switches discovered; debug/disable/tracepoint switches stay off.",
    ]
    for sym in symbols:
        if is_disabled(sym):
            lines.append(f"# CONFIG_{sym} is not set")
        else:
            lines.append(f"CONFIG_{sym}=y")
    return lines


def parse_config(path: str) -> dict[str, str]:
    values: dict[str, str] = {}
    with open(path, encoding="utf-8", errors="replace") as handle:
        for raw in handle:
            line = raw.strip()
            match = re.match(r"^(CONFIG_[A-Za-z0-9_]+)=(.*)$", line)
            if match:
                values[match.group(1)] = match.group(2)
                continue
            match = re.match(r"^# (CONFIG_[A-Za-z0-9_]+) is not set$", line)
            if match:
                values[match.group(1)] = "n"
    return values


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--kconfig", required=True, help="FinaSU kernel/Kconfig")
    parser.add_argument("--out", help="write fragment to this file instead of stdout")
    parser.add_argument("--assert-config", help="verify a final .config against the Kconfig")
    args = parser.parse_args()

    symbols = parse_kconfig(args.kconfig)
    enabled = [sym for sym in symbols if not is_disabled(sym)]
    disabled = [sym for sym in symbols if is_disabled(sym)]

    if args.assert_config:
        config = parse_config(args.assert_config)
        problems: list[str] = []
        for sym in enabled:
            got = config.get(f"CONFIG_{sym}")
            if got != "y":
                problems.append(f"CONFIG_{sym}: expected y, got {got or 'missing'}")
        for sym in disabled:
            got = config.get(f"CONFIG_{sym}")
            if got == "y":
                problems.append(f"CONFIG_{sym}: must stay disabled")
        if problems:
            print("::error::FinaSU capability config check failed")
            for item in problems:
                print(f"  {item}")
            return 1
        print(
            f"FinaSU capabilities OK: {len(enabled)} enabled, "
            f"{len(disabled)} intentionally disabled"
        )
        return 0

    lines = fragment_lines(symbols)
    text = "\n".join(lines) + "\n"
    if args.out:
        with open(args.out, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
        print(
            f"wrote {args.out}: {len(enabled)} FinaSU capabilities enabled, "
            f"{len(disabled)} disabled"
        )
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
