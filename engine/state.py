"""Workspace layout and file IO. The workspace is private to the user and lives outside the repo."""
from __future__ import annotations

import contextlib
import fcntl
import hashlib
import json
import os
import re
import time
from pathlib import Path
from typing import Any, Optional

import yaml

PROFILE_TEMPLATE = """# greenlight founder profile. Answers here feed founder-fit gates and the money model.
# Everything is optional; unanswered items show as 'unknown', never as guesses.
scale: L1                    # L1 replace-salary | L2 indie | L3 venture
geo: EU27
hours_per_week: null         # hours you can give this
runway_months: null          # months you can live without income from it
savings_eur: null
skills: []                   # e.g. [python, ml, sales, design]
audience: []                 # communities / lists / networks you already reach
will_not_do: []              # e.g. [cold calling, enterprise sales, adult content]
"""


def home(explicit: Optional[str] = None) -> Path:
    p = explicit or os.environ.get("GL_HOME")
    if p:
        return Path(p).expanduser().resolve()
    cwd = Path.cwd()
    for d in [cwd, *cwd.parents]:
        if (d / "greenlight.yaml").exists():
            return d
    return Path.home() / "greenlight-workspace"


def slugify(s: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
    return "-".join(s.split("-")[:6]) or "idea"


def now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def init(h: Path) -> None:
    (h / "ideas").mkdir(parents=True, exist_ok=True)
    if not (h / "greenlight.yaml").exists():
        (h / "greenlight.yaml").write_text(PROFILE_TEMPLATE, encoding="utf-8")
    (h / "ledger.jsonl").touch()


def profile(h: Path) -> dict:
    p = h / "greenlight.yaml"
    return yaml.safe_load(p.read_text(encoding="utf-8")) or {} if p.exists() else {}


def idea_dir(h: Path, slug: str) -> Path:
    return h / "ideas" / slug


def read_json(p: Path, default: Any) -> Any:
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


def write_json(p: Path, obj: Any) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(p)


def load_idea(h: Path, slug: str) -> dict:
    p = idea_dir(h, slug) / "idea.yaml"
    if not p.exists():
        raise SystemExit(f"no such idea: {slug} (looked in {p})")
    return yaml.safe_load(p.read_text(encoding="utf-8"))


def save_idea(h: Path, idea: dict) -> None:
    d = idea_dir(h, idea["slug"])
    d.mkdir(parents=True, exist_ok=True)
    (d / "idea.yaml").write_text(yaml.safe_dump(idea, sort_keys=False, allow_unicode=True), encoding="utf-8")


def list_ideas(h: Path) -> list[str]:
    d = h / "ideas"
    return sorted(p.name for p in d.iterdir() if (p / "idea.yaml").exists()) if d.exists() else []


def merge_claims(existing: list[dict], new: list[dict], role: str) -> list[dict]:
    """Claims from `role` replace that role's earlier claims; ids are prefixed with the role."""
    kept = [c for c in existing if c.get("role") != role]
    for c in new:
        c = dict(c)
        cid = str(c["id"])
        c["id"] = cid if cid.startswith(role + ".") else f"{role}.{cid}"
        c["role"] = role
        if c.get("factor") is None:
            pass
        kept.append(c)
    return kept


def remap_ids(result: dict, role: str) -> dict:
    """Prefix claim ids with the role everywhere they are referenced."""
    def pre(i): return i if str(i).startswith(role + ".") else f"{role}.{i}"
    out = dict(result)
    out["claims"] = [dict(c, id=pre(c["id"])) for c in result.get("claims") or []]
    facs = {}
    for fid, e in (result.get("factors") or {}).items():
        e = dict(e)
        if e.get("claims"):
            e["claims"] = [pre(i) for i in e["claims"]]
        facs[fid] = e
    out["factors"] = facs
    return out


def prereg_hash(obj: dict) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]


def ledger_append(h: Path, row: dict) -> None:
    with (h / "ledger.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


@contextlib.contextmanager
def lock(d: Path):
    """Exclusive lock on an idea directory. Parallel roles call `gl submit` concurrently; every read-modify-write of
    claims.json / factors.json / state.json must happen inside this lock and be short (no network inside)."""
    d.mkdir(parents=True, exist_ok=True)
    with open(d / ".lock", "w") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(fh, fcntl.LOCK_UN)
