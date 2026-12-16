#!/usr/bin/env python3
"""
Generate CloudFormation, Terraform, and docs from spec.yml files.

Usage:
    python scripts/generate.py            # write generated files.
    python scripts/generate.py --check    # fail if committed files differ.

Every folder that contains a spec.yml file gets:
    cloudformation/template.yml
    terraform/main.tf
    PERMISSIONS.md
and docs/permissions-matrix.md is rebuilt from all specs.

Requires: PyYAML, Jinja2, jsonschema, and `terraform` or `tofu` on PATH
(used to run `fmt` on the generated HCL and to catch HCL syntax errors).
"""

from __future__ import annotations

import argparse
import difflib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import yaml
from jinja2 import Environment, FileSystemLoader, StrictUndefined
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"

# When True, the generated templates ship with placeholder defaults for
# the principal ARN and ExternalID (handy for demos, risky for real use:
# someone could deploy without overriding them). Keep False for
# client-facing templates.
PLACEHOLDER_DEFAULTS = False

LEVELS = ["read-only", "session-access", "write", "elevated"]
READ_ACTION = re.compile(r"^[a-z0-9-]+:(Get|List|Describe|View|Lookup|Search)")
PRIVILEGE_SERVICES = {"iam", "sts", "organizations", "account"}
INLINE_POLICY_LIMIT = 10240  # Character limit for a role's inline policies.


class SpecError(Exception):
    pass


def as_list(value) -> list:
    if value is None:
        return []
    return [value] if isinstance(value, str) else list(value)


# ----------------------------------------------------------------------------
# Loading and resolving specs.
# ----------------------------------------------------------------------------

def load_specs() -> dict[str, dict]:
    schema = json.loads((SCRIPTS / "schema" / "spec.schema.json").read_text())
    validator = Draft202012Validator(schema)
    specs: dict[str, dict] = {}
    errors: list[str] = []

    for path in sorted(ROOT.rglob("spec.yml")):
        rel = path.relative_to(ROOT)
        if any(part.startswith(".") for part in rel.parts):
            continue
        data = yaml.safe_load(path.read_text())
        problems = sorted(
            validator.iter_errors(data),
            key=(lambda e: list(e.path))
        )
        for problem in problems:
            where = ".".join(str(p) for p in problem.path) or "(root)"
            errors.append(f"{rel}: {where}: {problem.message}")
        if problems:
            continue
        if path.parent.name != data["name"]:
            errorMessage = "".join([
                f"{rel}: name '{data['name']}' must match folder ",
                f"'{path.parent.name}'",
            ])
            errors.append(errorMessage)
            continue
        if data["name"] in specs:
            errors.append(f"{rel}: duplicate spec name '{data['name']}'")
            continue
        data["_path"] = path
        specs[data["name"]] = data

    if errors:
        raise SpecError("\n".join(errors))
    return specs


def pascal(slug: str) -> str:
    return "".join(part.capitalize() for part in slug.split("-"))


def normalize_conditions(raw: dict | None) -> dict:
    """
    Make every condition value a list of strings so both formats render alike.
    """
    result: dict = {}
    for op, pairs in (raw or {}).items():
        result[op] = {key: [str(v) for v in as_list(vals)]
                      for key, vals in pairs.items()}
    return result


def resolve(name: str, specs: dict, memo: dict, stack: tuple = ()) -> dict:
    if name in memo:
        return memo[name]
    if name in stack:
        raise SpecError(f"extends cycle: {' -> '.join(stack + (name,))}")
    if name not in specs:
        raise SpecError(
            f"'{stack[-1] if stack else name}' extends unknown spec '{name}'"
        )

    spec = specs[name]
    parent_names = as_list(spec.get("extends"))
    parents = [resolve(p, specs, memo, stack + (name,)) for p in parent_names]

    managed: list[str] = []
    statements: list[dict] = []
    for parent in parents:
        for arn in parent["managed_policies"]:
            if arn not in managed:
                managed.append(arn)
        for st in parent["statements"]:
            inherited = dict(st)
            parentName = parent["name"]
            inherited["inherited_from"] = st["inherited_from"] or parentName
            statements.append(inherited)
    for arn in spec.get("managed_policies", []):
        if arn not in managed:
            managed.append(arn)
    for st in spec.get("statements", []):
        statements.append({
            "sid": st["sid"],
            "why": st["why"],
            "effect": st["effect"],
            "actions": list(st["actions"]),
            "resources": list(st.get("resources", ["*"])),
            "conditions": normalize_conditions(st.get("conditions")),
            "wildcard_reason": st.get("wildcard_reason"),
            "inherited_from": None,
        })

    seen: set[str] = set()
    for st in statements:
        if st["sid"] in seen:
            errorMessage = "".join([
                f"{name}: duplicate statement sid '{st['sid']}' ",
                "(inherited statements cannot be overridden)"
            ])
            raise SpecError(errorMessage)
        seen.add(st["sid"])

    def pick(key, default):
        if key in spec:
            return spec[key]
        if parents:
            return parents[-1][key]
        return default

    resolved = {
        "name": name,
        "title": spec["title"],
        "description": spec["description"],
        "access_level": spec["access_level"],
        "role_name": spec.get("role_name") or f"Consultant{pascal(name)}Role",
        "max_session_hours": pick("max_session_hours", 4),
        "require_mfa": pick("require_mfa", True),
        "extends": parent_names,
        "managed_policies": managed,
        "statements": statements,
        "dir": spec["_path"].parent,
        "spec_path": spec["_path"].relative_to(ROOT).as_posix(),
    }
    memo[name] = resolved
    return resolved


# ----------------------------------------------------------------------------
# Lint rules (these run on the fully resolved role).
# ----------------------------------------------------------------------------

def lint(role: dict, memo: dict) -> list[str]:
    errs: list[str] = []
    name, level = role["name"], role["access_level"]
    rank = LEVELS.index(level)

    for parent_name in role["extends"]:
        parent = memo[parent_name]
        if LEVELS.index(parent["access_level"]) > rank:
            errorMessage = "".join([
                f"{name}: access_level '{level}' is lower than ",
                f"'{parent['access_level']}' inherited from {parent_name}",
            ])
            errs.append(errorMessage)

    allows = [st for st in role["statements"] if st["effect"] == "Allow"]
    denies = [st for st in role["statements"] if st["effect"] == "Deny"]

    for st in allows:
        for action in st["actions"]:
            service, verb = action.split(":", 1)
            if verb == "*" and rank < LEVELS.index("write"):
                errorMessage = "".join([
                    f"{name}: {st['sid']}: '{action}' is a service-wide ",
                    f"wildcard; not allowed at level '{level}'",
                ])
                errs.append(errorMessage)
            if (service in PRIVILEGE_SERVICES
                    and not READ_ACTION.match(action)
                    and level != "elevated"):
                errorMessage = "".join([
                    f"{name}: {st['sid']}: '{action}' changes identity or ",
                    "organization settings; requires level 'elevated'",
                ])
                errs.append(errorMessage)
            if level == "read-only" and not READ_ACTION.match(action):
                errorMessage = "".join([
                    f"{name}: {st['sid']}: '{action}' is not a read action; ",
                    "a read-only role may only ",
                    "Get/List/Describe/View/Lookup/Search"
                ])
                errs.append(errorMessage)
        if "*" in st["resources"] and not st["wildcard_reason"] and any(
            not READ_ACTION.match(a) for a in st["actions"]
        ):
            errorMessage = "".join([
                f"{name}: {st['sid']}: non-read actions on Resource '*'; ",
                "scope the resources or add a wildcard_reason",
            ])
            errs.append(errorMessage)
    if level == "read-only" and not denies:
        errorMessage = "".join([
            f"{name}: read-only roles must include an explicit Deny ",
            "statement for reading data and secrets",
        ])
        errs.append(errorMessage)
    document = {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Sid": st["sid"],
                "Effect": st["effect"],
                "Action": st["actions"],
                "Resource": st["resources"]
            }
            for st in role["statements"]
        ],
    }
    size = len(json.dumps(document, separators=(",", ":")))
    if size > INLINE_POLICY_LIMIT:
        errorMessage = "".join([
            f"{name}: inline policy is about {size} characters; ",
            f"IAM allows {INLINE_POLICY_LIMIT}",
        ])
        errs.append(errorMessage)
    return errs


# ----------------------------------------------------------------------------
# Rendering.
# ----------------------------------------------------------------------------

def make_env() -> Environment:
    env = Environment(
        loader=FileSystemLoader(str(SCRIPTS / "templates")),
        trim_blocks=True,
        lstrip_blocks=True,
        keep_trailing_newline=True,
        undefined=StrictUndefined,
    )
    env.filters["q"] = lambda v: json.dumps(v, ensure_ascii=False)
    # HCL strings: JSON quoting plus escaping of interpolation
    # sequences, so IAM policy variables such as ${aws:userid} survive
    # as literal text.
    env.filters["hq"] = lambda v: json.dumps(
        v,
        ensure_ascii=False
    ).replace("${", "$${").replace("%{", "%%{")
    env.filters["code"] = lambda v: f"`{v}`"
    return env


def format_hcl(text: str, label: str, require_formatter: bool) -> str:
    binary = shutil.which("terraform") or shutil.which("tofu")
    if not binary:
        if require_formatter:
            errorMessage = "".join([
                "terraform or tofu must be on PATH to format HCL ",
                "(needed for --check)",
            ])
            raise SpecError(errorMessage)
        print(
            f"warning: no terraform/tofu on PATH; {label} was not formatted",
            file=sys.stderr
        )
        return text
    proc = subprocess.run(
        [binary, "fmt", "-"],
        input=text,
        capture_output=True,
        text=True
    )
    if proc.returncode != 0:
        raise SpecError(f"{label}: generated HCL is invalid:\n{proc.stderr}")
    return proc.stdout


def render_all(roles: list[dict], require_formatter: bool) -> dict[Path, str]:
    env = make_env()
    out: dict[Path, str] = {}
    for role in roles:
        has_wildcard_allow = any(
            st["effect"] == "Allow" and "*" in st["resources"]
            for st in role["statements"]
        )
        ctx = dict(
            role,
            placeholder_defaults=PLACEHOLDER_DEFAULTS,
            has_wildcard_allow=has_wildcard_allow,
        )
        folder = role["dir"]
        out[folder / "cloudformation" / "template.yml"] = env.get_template(
            "cloudformation.yml.j2"
        ).render(**ctx)
        tf = env.get_template("main.tf.j2").render(**ctx)
        out[folder / "terraform" / "main.tf"] = format_hcl(
            tf,
            f"{role['name']}/main.tf",
            require_formatter
        )
        out[folder / "PERMISSIONS.md"] = env.get_template(
            "permissions.md.j2"
        ).render(**ctx)
    out[ROOT / "docs" / "permissions-matrix.md"] = render_matrix(roles)
    return out


def render_matrix(roles: list[dict]) -> str:
    groups: list[tuple[str, str]] = []  # (column label, kind)
    for role in roles:
        for arn in role["managed_policies"]:
            label = arn.rsplit("/", 1)[-1]
            if (label, "managed") not in groups:
                groups.append((label, "managed"))
        for st in role["statements"]:
            key = (st["sid"], st["effect"].lower())
            if key not in groups:
                groups.append(key)

    def cell(role: dict, label: str, kind: str) -> str:
        if kind == "managed":
            for a in role["managed_policies"]:
                if (any(a.rsplit("/", 1)[-1]) == label):
                    return "✓"
        for s in role["statements"]:
            if (any(s["sid"]) == label):
                return "✓"
        return ""

    header = ["Service", "Access level"]
    header += [f"{label}{' (deny)' if kind == 'deny' else ''}"
               for label, kind in groups]
    lines = [
        "<!-- GENERATED by scripts/generate.py. Do not edit by hand. -->",
        "# Permissions matrix",
        "",
    ]
    lines.append("".join([
        "Which permission groups each service's role includes. "
        "Managed policies are AWS-maintained; ",
    ]))
    lines.append("".join([
        "other columns are statements defined in each service's `spec.yml`. ",
        "See each folder's ",
    ]))
    lines += [
        "`PERMISSIONS.md` for the actions behind every column.",
        "",
        "| " + " | ".join(header) + " |",
        "|" + "|".join(["---"] * len(header)) + "|",
    ]
    for role in roles:
        link = "".join([
            f"[{role['title']}](../{role['dir'].relative_to(ROOT).as_posix()}",
            "/PERMISSIONS.md)",
        ])
        row = [link, role["access_level"]]
        row += [cell(role, label, kind) for label, kind in groups]
        lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines) + "\n"


# ----------------------------------------------------------------------------
# Entry point.
# ----------------------------------------------------------------------------

def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="exit 1 if any generated file is out of date"
    )
    args = parser.parse_args()

    try:
        specs = load_specs()
        if not specs:
            raise SpecError("no spec.yml files found")
        memo: dict[str, dict] = {}
        roles = [resolve(name, specs, memo) for name in sorted(specs)]
        roles.sort(key=lambda r: (LEVELS.index(r["access_level"]), r["name"]))
        problems = [e for role in roles for e in lint(role, memo)]
        if problems:
            raise SpecError("\n".join(problems))
        outputs = render_all(roles, require_formatter=args.check)
    except SpecError as exc:
        print(f"error:\n{exc}", file=sys.stderr)
        return 2

    if args.check:
        stale = 0
        for path, text in sorted(outputs.items()):
            rel = path.relative_to(ROOT).as_posix()
            current = path.read_text() if path.exists() else None
            if current != text:
                stale += 1
                print(f"out of date: {rel}", file=sys.stderr)
                diff = difflib.unified_diff(
                    (current or "").splitlines(),
                    text.splitlines(),
                    f"committed/{rel}",
                    f"generated/{rel}",
                    lineterm=""
                )
                print("\n".join(list(diff)[:40]), file=sys.stderr)
        if stale:
            message = ''.join([
                f"\n{stale} file(s) out of date. ",
                "Run: python scripts/generate.py",
            ])
            print(message, file=sys.stderr)
            return 1
        print(f"ok: {len(outputs)} generated files match their specs")
        return 0

    for path, text in sorted(outputs.items()):
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists() and (path.read_text() == text):
            status = "unchanged"
        else:
            status = "wrote"

        if status == "wrote":
            path.write_text(text)
        print(f"{status:9} {path.relative_to(ROOT).as_posix()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
