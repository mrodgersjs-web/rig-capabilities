#!/usr/bin/env python3
"""JakeBrain v30 LiteLLM Registration Helper (`appliance/register_litellm.py`).

Idempotently generates and inserts 12 LiteLLM `model_list` entries (6 JakeBrain v30
cognitive models x 2 nodes: primary `rig48gb` + hot-standby `rig36gb`) using pure
text/YAML-safe block markers (`# JAKEBRAIN-V30-APPLIANCE:BEGIN` ... `# JAKEBRAIN-V30-APPLIANCE:END`).

Defaults to `--dry-run` (does not write unless `--apply` is passed).
Creates a `.bak.<timestamp>` backup before modifying `--config`.
No PyYAML dependency. Python 3.9+ stdlib only.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shutil
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

BEGIN_MARKER = "# JAKEBRAIN-V30-APPLIANCE:BEGIN"
END_MARKER = "# JAKEBRAIN-V30-APPLIANCE:END"

DEFAULT_PRIMARY_URL = "http://192.168.68.62:18890/v1"
DEFAULT_STANDBY_URL = "http://192.168.68.52:18890/v1"
DEFAULT_API_KEY_REF = "os.environ/JAKEBRAIN_API_KEY"
LAN_LOCAL_FALLBACK_KEY = "jakebrain-lan-local"

JAKEBRAIN_MODELS: Tuple[str, ...] = (
    "jakebrain-v30-auto",
    "jakebrain-v30-l0-reflex",
    "jakebrain-v30-l1-fast",
    "jakebrain-v30-l2-deliberate",
    "jakebrain-v30-l3-deep",
    "jakebrain-v30-l4-council",
)


def build_model_entries(
    primary_url: str = DEFAULT_PRIMARY_URL,
    standby_url: str = DEFAULT_STANDBY_URL,
    api_key_ref: str = DEFAULT_API_KEY_REF,
    timeout: int = 60,
    rpm: int = 120,
) -> List[Dict[str, Any]]:
    """Return the 12 structured LiteLLM model_list entries (6 models x 2 nodes)."""
    p_url = primary_url.strip().rstrip("/")
    s_url = standby_url.strip().rstrip("/")
    nodes: Tuple[Tuple[str, str, str, int], ...] = (
        ("rig48gb", "primary", p_url, 1),
        ("rig36gb", "standby", s_url, 2),
    )
    entries: List[Dict[str, Any]] = []
    for model_name in JAKEBRAIN_MODELS:
        for node_name, role, base_url, order in nodes:
            entries.append(
                {
                    "model_name": model_name,
                    "litellm_params": {
                        "model": f"openai/{model_name}",
                        "api_base": base_url,
                        "api_key": api_key_ref,
                        "timeout": int(timeout),
                        "rpm": int(rpm),
                        "order": order,
                    },
                    "model_info": {
                        "id": f"{model_name}-{node_name}",
                        "node": node_name,
                        "role": role,
                    },
                }
            )
    return entries


def render_yaml_block(
    primary_url: str = DEFAULT_PRIMARY_URL,
    standby_url: str = DEFAULT_STANDBY_URL,
    api_key_ref: str = DEFAULT_API_KEY_REF,
    timeout: int = 60,
    rpm: int = 120,
    indent: str = "  ",
) -> str:
    """Render the YAML-safe marked block containing all 12 LiteLLM model_list entries."""
    entries = build_model_entries(
        primary_url=primary_url,
        standby_url=standby_url,
        api_key_ref=api_key_ref,
        timeout=timeout,
        rpm=rpm,
    )
    lines: List[str] = [f"{indent}{BEGIN_MARKER}"]
    for entry in entries:
        lp = entry["litellm_params"]
        mi = entry["model_info"]
        lines.append(f"{indent}- model_name: {entry['model_name']}")
        lines.append(f"{indent}  litellm_params:")
        lines.append(f"{indent}    model: {lp['model']}")
        lines.append(f"{indent}    api_base: {lp['api_base']}")
        lines.append(f"{indent}    api_key: {lp['api_key']}")
        lines.append(f"{indent}    timeout: {lp['timeout']}")
        lines.append(f"{indent}    rpm: {lp['rpm']}")
        lines.append(f"{indent}    order: {lp['order']}")
        lines.append(f"{indent}  model_info:")
        lines.append(f"{indent}    id: {mi['id']}")
        lines.append(f"{indent}    node: {mi['node']}")
        lines.append(f"{indent}    role: {mi['role']}")
    lines.append(f"{indent}{END_MARKER}")
    return "\n".join(lines) + "\n"


def _detect_model_list_indent(lines: List[str], ml_idx: int) -> str:
    """Detect the indentation used for items under model_list: (default 2 spaces)."""
    for idx in range(ml_idx + 1, len(lines)):
        line = lines[idx]
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if not line[0].isspace():
            break
        m = re.match(r"^(\s*)-\s+", line)
        if m:
            return m.group(1)
    return "  "


def merge_into_config_text(
    existing_text: str,
    primary_url: str = DEFAULT_PRIMARY_URL,
    standby_url: str = DEFAULT_STANDBY_URL,
    api_key_ref: str = DEFAULT_API_KEY_REF,
) -> Tuple[str, str]:
    """Idempotently insert or replace the marked block under model_list:.

    Returns (updated_text, operation) where operation is one of:
      - "replaced_existing_block"
      - "inserted_under_model_list"
      - "appended_new_model_list"
    """
    normalized = existing_text.replace("\r\n", "\n")

    # 1. Replace existing marked block if both markers exist
    marker_re = re.compile(
        rf"(?m)^(?P<indent>[ \t]*){re.escape(BEGIN_MARKER)}\n.*?^[ \t]*{re.escape(END_MARKER)}\n?",
        re.DOTALL,
    )
    match = marker_re.search(normalized)
    if match:
        indent = match.group("indent")
        block = render_yaml_block(
            primary_url=primary_url,
            standby_url=standby_url,
            api_key_ref=api_key_ref,
            indent=indent,
        )
        updated = normalized[: match.start()] + block + normalized[match.end() :]
        return updated, "replaced_existing_block"

    # 2. Locate top-level `model_list:` section
    lines = normalized.splitlines(keepends=True)
    ml_idx: Optional[int] = None
    for i, line in enumerate(lines):
        if re.match(r"^model_list\s*:\s*(#.*)?$", line):
            ml_idx = i
            break

    if ml_idx is not None:
        indent = _detect_model_list_indent(lines, ml_idx)
        block = render_yaml_block(
            primary_url=primary_url,
            standby_url=standby_url,
            api_key_ref=api_key_ref,
            indent=indent,
        )
        # Find where the next top-level YAML key starts after model_list:
        insert_idx = len(lines)
        for j in range(ml_idx + 1, len(lines)):
            line = lines[j]
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            if not line[0].isspace():
                insert_idx = j
                break

        # Trim trailing blank lines immediately before insert_idx so spacing stays clean
        prefix = "".join(lines[:insert_idx])
        suffix = "".join(lines[insert_idx:])
        if prefix and not prefix.endswith("\n"):
            prefix += "\n"
        updated = prefix + block + ("\n" + suffix if suffix and not suffix.startswith("\n") else suffix)
        return updated, "inserted_under_model_list"

    # 3. No model_list: present yet -> append a new model_list: section
    block = render_yaml_block(
        primary_url=primary_url,
        standby_url=standby_url,
        api_key_ref=api_key_ref,
        indent="  ",
    )
    prefix = normalized
    if prefix and not prefix.endswith("\n"):
        prefix += "\n"
    if prefix and not prefix.endswith("\n\n"):
        prefix += "\n"
    updated = prefix + "model_list:\n" + block
    return updated, "appended_new_model_list"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="register_litellm.py",
        description="Idempotently register 12 JakeBrain v30 Appliance entries (6 models x 2 nodes) into LiteLLM config.yaml.",
    )
    parser.add_argument(
        "--config",
        default="",
        help="Path to LiteLLM config.yaml (optional in dry-run; required with --apply)",
    )
    parser.add_argument(
        "--primary-url",
        default=DEFAULT_PRIMARY_URL,
        help=f"Primary rig48gb OpenAI-compatible base URL (default: {DEFAULT_PRIMARY_URL})",
    )
    parser.add_argument(
        "--standby-url",
        default=DEFAULT_STANDBY_URL,
        help=f"Hot-standby rig36gb OpenAI-compatible base URL (default: {DEFAULT_STANDBY_URL})",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Write changes to --config (creates .bak.<timestamp> backup first). Default is dry-run.",
    )
    parser.add_argument(
        "--lan-local-key",
        action="store_true",
        help=f"Use {LAN_LOCAL_FALLBACK_KEY!r} instead of {DEFAULT_API_KEY_REF!r}",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="Emit JSON output",
    )
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    api_key_ref = LAN_LOCAL_FALLBACK_KEY if args.lan_local_key else DEFAULT_API_KEY_REF
    entries = build_model_entries(
        primary_url=args.primary_url,
        standby_url=args.standby_url,
        api_key_ref=api_key_ref,
    )
    yaml_block = render_yaml_block(
        primary_url=args.primary_url,
        standby_url=args.standby_url,
        api_key_ref=api_key_ref,
    )

    config_path: Optional[Path] = Path(args.config).expanduser() if str(args.config).strip() else None
    backup_path: Optional[str] = None
    operation = "preview_only"
    config_exists = bool(config_path and config_path.is_file())
    changed = True

    if args.apply:
        if config_path is None:
            print(json.dumps({"ok": False, "error": "--apply requires --config <path/to/config.yaml>"}), file=sys.stderr)
            return 1
        existing_text = config_path.read_text(encoding="utf-8") if config_exists else ""
        updated_text, operation = merge_into_config_text(
            existing_text=existing_text,
            primary_url=args.primary_url,
            standby_url=args.standby_url,
            api_key_ref=api_key_ref,
        )
        changed = updated_text != existing_text.replace("\r\n", "\n")
        if config_exists:
            ts = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            bak = Path(f"{config_path}.bak.{ts}")
            shutil.copy2(config_path, bak)
            backup_path = str(bak)
        config_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = Path(f"{config_path}.tmp.{os.getpid()}")
        tmp_path.write_text(updated_text, encoding="utf-8")
        os.replace(tmp_path, config_path)
    elif config_path is not None and config_exists:
        existing_text = config_path.read_text(encoding="utf-8")
        updated_text, operation = merge_into_config_text(
            existing_text=existing_text,
            primary_url=args.primary_url,
            standby_url=args.standby_url,
            api_key_ref=api_key_ref,
        )
        changed = updated_text != existing_text.replace("\r\n", "\n")

    report: Dict[str, Any] = {
        "ok": True,
        "dry_run": not bool(args.apply),
        "applied": bool(args.apply),
        "operation": operation,
        "changed": changed,
        "config_path": str(config_path) if config_path else None,
        "config_exists": config_exists,
        "backup_path": backup_path,
        "primary_url": args.primary_url.strip().rstrip("/"),
        "standby_url": args.standby_url.strip().rstrip("/"),
        "api_key_ref": api_key_ref,
        "models_count": len(JAKEBRAIN_MODELS),
        "entries_count": len(entries),
        "models": list(JAKEBRAIN_MODELS),
        "markers": {"begin": BEGIN_MARKER, "end": END_MARKER},
        "yaml_block": yaml_block,
    }

    if args.as_json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        mode = "APPLIED" if report["applied"] else "DRY-RUN"
        print(
            f"LITELLM REGISTER [{mode}] entries={report['entries_count']} "
            f"op={report['operation']} primary={report['primary_url']} standby={report['standby_url']}"
        )
        if backup_path:
            print(f"Backup: {backup_path}")
        if not report["applied"]:
            print(yaml_block)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
