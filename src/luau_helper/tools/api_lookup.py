"""Tool 1: look up Roblox classes and members in the real Roblox API dump.

The dump (data/api-dump.json) is the official engine API description that Roblox Studio
ships; scripts/fetch_api_dump.py downloads it. The agent must answer API questions from
this data instead of from the model's memory.

Инструмент 1: ищет класс (и при желании его член — метод, свойство, событие) в API-дампе.
Если класса или члена нет — честно возвращает ошибку и похожие имена (did_you_mean).
"""
import difflib
import json
import os
import re
from functools import lru_cache

DEFAULT_DUMP = os.path.join("data", "api-dump.json")
NAME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,63}$")
MAX_MEMBERS = 40            # сколько членов класса отдаём модели за раз (иначе ответ огромный)

SCHEMA = {
    "name": "lookup_roblox_api",
    "description": ("Look up a Roblox engine class, and optionally one of its members (method, property, "
                    "event, callback), in the official Roblox API dump. Use it for any question about "
                    "what a class has, method parameters, return types, deprecation or security."),
    "parameters": {
        "type": "object",
        "properties": {
            "class_name": {"type": "string", "description": "Exact class name, e.g. TweenService, Players, BasePart"},
            "member": {"type": "string", "description": "Optional member name, e.g. Create, LocalPlayer, Touched"},
        },
        "required": ["class_name"],
        "additionalProperties": False,
    },
}


def validate_args(args):
    """Return an error string, or None if the arguments are fine."""
    if not isinstance(args, dict):
        return "arguments must be a JSON object"
    extra = set(args) - {"class_name", "member"}
    if extra:
        return f"unknown argument(s): {', '.join(sorted(extra))}"
    name = args.get("class_name")
    if not isinstance(name, str) or not NAME_RE.match(name):
        return "class_name must be a Roblox identifier like 'TweenService'"
    member = args.get("member")
    if member is not None and (not isinstance(member, str) or not NAME_RE.match(member)):
        return "member must be an identifier like 'Create' (or omitted)"
    return None


@lru_cache(maxsize=4)
def load_dump(path=None):
    """Read the dump once and index classes by lower-case name."""
    path = path or os.environ.get("API_DUMP_PATH", DEFAULT_DUMP)
    if not os.path.exists(path):
        raise FileNotFoundError(f"API dump not found at {path}; run: python scripts/fetch_api_dump.py")
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return {c["Name"].lower(): c for c in data["Classes"]}


def _type_name(t):
    return t.get("Name", "?") if isinstance(t, dict) else str(t)


def _member_summary(m):
    out = {"name": m["Name"], "member_type": m["MemberType"]}
    if "Deprecated" in (m.get("Tags") or []):
        out["deprecated"] = True
    return out


def _member_details(m, owner):
    d = {"name": m["Name"], "member_type": m["MemberType"], "defined_in": owner, "tags": m.get("Tags") or []}
    if "Parameters" in m:
        d["parameters"] = [{"name": p["Name"], "type": _type_name(p["Type"])} for p in m["Parameters"]]
    if "ReturnType" in m:
        d["return_type"] = _type_name(m["ReturnType"])
    if "ValueType" in m:
        d["value_type"] = _type_name(m["ValueType"])
    sec = m.get("Security")
    if sec:
        d["security"] = sec if isinstance(sec, str) else sec
    return d


def lookup_roblox_api(class_name, member=None, dump_path=None):
    classes = load_dump(dump_path)
    cls = classes.get(class_name.lower())
    if cls is None:
        names = [c["Name"] for c in classes.values()]
        return {"ok": False, "error": f"class '{class_name}' not found in the Roblox API dump",
                "did_you_mean": difflib.get_close_matches(class_name, names, n=3, cutoff=0.6)}

    if member is None:
        members = [_member_summary(m) for m in cls.get("Members", [])]
        return {"ok": True, "class": cls["Name"], "superclass": cls.get("Superclass"),
                "tags": cls.get("Tags") or [], "members_total": len(members),
                "members": members[:MAX_MEMBERS],
                "note": (f"showing {MAX_MEMBERS} of {len(members)} own members; inherited members are in the superclass"
                         if len(members) > MAX_MEMBERS else "own members only; inherited members are in the superclass")}

    # ищем член в самом классе, потом вверх по цепочке наследования (BasePart -> PVInstance -> Instance)
    seen, cur = [], cls
    while cur is not None:
        for m in cur.get("Members", []):
            if m["Name"].lower() == member.lower():
                return {"ok": True, "class": cls["Name"], "member": _member_details(m, cur["Name"])}
        seen += [m["Name"] for m in cur.get("Members", [])]
        sup = cur.get("Superclass")
        cur = classes.get(sup.lower()) if sup and sup != "<<<ROOT>>>" else None
    return {"ok": False, "error": f"'{member}' is not a member of {cls['Name']} or its superclasses",
            "did_you_mean": difflib.get_close_matches(member, seen, n=3, cutoff=0.6)}


def run(args):
    return lookup_roblox_api(args["class_name"], args.get("member"))
