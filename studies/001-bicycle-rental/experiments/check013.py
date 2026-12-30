#!/usr/bin/env python3
"""Check Experiment 013 format, references, freeze hashes, and public fixtures.

Standard library only. Arithmetic is interpreted from an explicit AST allowlist;
candidate text is never passed to eval/exec. Passing these checks establishes
neither empirical validity nor business value. The JSON Schema documents the
contract; this checker implements explicit checks rather than a schema engine.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import math
from pathlib import Path
import re
import sys
from typing import Any


STUDY = Path("studies/001-bicycle-rental")
PURPOSE = "自転車レンタル事業を良くするために、何を改善すべきかを明らかにする。"
OUTPUT = "何を改善すべきか、その理由と根拠を説明した事業評価報告書。モデルはそのための手段とする。"
RELATION_TYPES = {
    "accounting_identity", "conservation", "definition", "observation",
    "assumption", "hypothesis", "estimate",
}
DECISION_IDS = {"Q1", "Q2", "Q3", "Q4", "Q5", "Q6"}
FIELDS = {
    "actors": {"id": str, "name": str, "role": str},
    "variables": {
        "id": str, "name": str, "level": str, "kind": str, "unit": str,
        "time_basis": str, "spatial_basis": str, "status": str,
        "evidence_ids": list, "notes": str,
    },
    "relations": {
        "id": str, "type": str, "from": list, "to": list,
        "explanation": str, "conditions": str, "evidence_ids": list,
        "falsifier": str, "decision_ids": list,
    },
    "decisions": {
        "id": str, "title": str, "actor": str, "options": list,
        "baseline": str, "criterion": str, "value_dimensions": list,
        "unknown_ids": list, "relation_ids": list, "next_evidence": str,
        "status": str,
    },
    "unknowns": {
        "id": str, "question": str, "decision_ids": list,
        "needed_observation": str, "alternative_explanations": list,
    },
    "complexity_cards": {
        "id": str, "component": str, "decision_ids": list,
        "relation_ids": list, "without": str, "with": str,
        "new_decision_or_boundary": str, "needed_evidence": str,
        "burden": dict, "ablation_result": str, "disposition": str,
    },
    "equations": {
        "id": str, "expression": str, "parameters": dict,
        "output_unit": str, "applicability": str,
    },
}
TOP_FIELDS = {
    "model_id": str, "purpose": str, "output": str, "scope": dict,
    "source_knowledge_ids": list, **{name: list for name in FIELDS},
}


class CheckError(ValueError):
    """Invalid input or unsupported expression, without executing it."""


def unique_json_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise CheckError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def load_json(path: Path) -> Any:
    def reject_constant(value: str) -> None:
        raise CheckError(f"non-finite JSON number: {value}")

    return json.loads(
        path.read_text(encoding="utf-8"), object_pairs_hook=unique_json_object,
        parse_constant=reject_constant,
    )


def numeric(value: Any) -> int | float:
    if type(value) not in (int, float):
        raise CheckError("numeric values must be int/float, never bool")
    try:
        finite = math.isfinite(value)
    except (OverflowError, ValueError):
        finite = False
    if not finite:
        raise CheckError("non-finite or unbounded numeric value")
    return value


def arithmetic(expression: str, parameters: dict[str, Any]) -> int | float:
    """Interpret only numbers, declared names, + - * /, unary signs, min/max."""
    if not isinstance(expression, str) or not 1 <= len(expression) <= 2048:
        raise CheckError("expression must contain 1..2048 characters")
    if not isinstance(parameters, dict):
        raise CheckError("parameters must be an object")
    for value in parameters.values():
        numeric(value)
    try:
        tree = ast.parse(expression, mode="eval")
    except (SyntaxError, RecursionError) as error:
        raise CheckError("invalid expression syntax") from error
    if sum(1 for _ in ast.walk(tree)) > 256:
        raise CheckError("expression exceeds AST node budget")

    def visit(node: ast.AST, depth: int = 0) -> int | float:
        if depth > 32:
            raise CheckError("expression exceeds depth budget")
        if isinstance(node, ast.Expression):
            return visit(node.body, depth + 1)
        if isinstance(node, ast.Constant):
            return numeric(node.value)
        if isinstance(node, ast.Name):
            if node.id not in parameters:
                raise CheckError(f"undeclared parameter: {node.id}")
            return numeric(parameters[node.id])
        if isinstance(node, ast.UnaryOp) and type(node.op) in (ast.UAdd, ast.USub):
            value = visit(node.operand, depth + 1)
            return numeric(value if isinstance(node.op, ast.UAdd) else -value)
        if isinstance(node, ast.BinOp) and type(node.op) in (ast.Add, ast.Sub, ast.Mult, ast.Div):
            left = visit(node.left, depth + 1)
            right = visit(node.right, depth + 1)
            try:
                if isinstance(node.op, ast.Add):
                    result = left + right
                elif isinstance(node.op, ast.Sub):
                    result = left - right
                elif isinstance(node.op, ast.Mult):
                    result = left * right
                else:
                    result = left / right
            except (ArithmeticError, OverflowError) as error:
                raise CheckError(f"invalid arithmetic: {type(error).__name__}") from error
            return numeric(result)
        if isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name) or node.func.id not in {"min", "max"}:
                raise CheckError("only min/max function calls are supported")
            if node.keywords or len(node.args) < 2:
                raise CheckError("min/max require at least two positional arguments")
            values = [visit(value, depth + 1) for value in node.args]
            return numeric(min(values) if node.func.id == "min" else max(values))
        raise CheckError(f"unsupported AST node: {type(node).__name__}")

    return visit(tree)


def validate_model(model: Any, knowledge: Any) -> list[str]:
    errors: list[str] = []

    def err(where: str, message: str) -> None:
        errors.append(f"{where}: {message}")

    def fields(obj: Any, spec: dict[str, type], where: str, optional: set[str] | None = None) -> bool:
        if not isinstance(obj, dict):
            err(where, "must be an object")
            return False
        for key, expected in spec.items():
            value = obj.get(key)
            if not isinstance(value, expected):
                err(f"{where}.{key}", f"required {expected.__name__}")
            elif expected is str and not value.strip():
                err(f"{where}.{key}", "must not be empty")
        extras = set(obj) - set(spec) - (optional or set())
        if extras:
            err(where, f"unexpected fields: {sorted(extras)}")
        return True

    def strings(value: Any, where: str, minimum: int = 0, unique: bool = True) -> list[str]:
        if not isinstance(value, list):
            return []
        valid = [v for v in value if isinstance(v, str) and v.strip()]
        if len(valid) != len(value):
            err(where, "must be an array of nonempty strings")
        if len(value) < minimum:
            err(where, f"needs at least {minimum} items")
        if unique and len(set(valid)) != len(valid):
            err(where, "duplicate entries")
        return valid

    if not fields(model, TOP_FIELDS, "model"):
        return errors
    for field, expected in {"model_id": "V0", "purpose": PURPOSE, "output": OUTPUT}.items():
        if model.get(field) != expected:
            err(field, "does not match the frozen contract")
    if model.get("scope") == {}:
        err("scope", "must not be empty")

    collections: dict[str, list[dict[str, Any]]] = {}
    ids: dict[str, set[str]] = {}
    for name, spec in FIELDS.items():
        raw = model.get(name, [])
        rows = raw if isinstance(raw, list) else []
        if not rows:
            err(name, "must contain at least one entry")
        maximum = {"variables": 36, "relations": 28, "complexity_cards": 8}.get(name)
        if maximum is not None and len(rows) > maximum:
            err(name, f"exceeds {maximum} entries")
        if name == "decisions" and len(rows) != 6:
            err(name, "must contain exactly six entries")
        collections[name] = []
        ids[name] = set()
        for index, row in enumerate(rows):
            where = f"{name}[{index}]"
            optional = {"equation_id"} if name == "relations" else set()
            if not fields(row, spec, where, optional):
                continue
            collections[name].append(row)
            ident = row.get("id")
            if isinstance(ident, str):
                if ident in ids[name]:
                    err(where, f"duplicate id: {ident}")
                ids[name].add(ident)
            for key, kind in spec.items():
                if kind is list:
                    minimum = {"options": 2, "value_dimensions": 1, "alternative_explanations": 1}.get(key, 0)
                    strings(row.get(key), f"{where}.{key}", minimum)
            if name == "variables" and (not isinstance(row.get("level"), str) or row["level"] not in {"Macro", "Meso", "Micro"}):
                err(where, "invalid level")
            if name == "relations":
                if not isinstance(row.get("type"), str) or row["type"] not in RELATION_TYPES:
                    err(where, "invalid relation type")
                if "equation_id" in row and (not isinstance(row["equation_id"], str) or not row["equation_id"]):
                    err(where, "equation_id must be a nonempty string")
            if name == "complexity_cards" and row.get("burden") == {}:
                err(where, "burden must not be empty")
            if name == "equations" and isinstance(row.get("parameters"), dict):
                params = row["parameters"]
                if not params:
                    err(where, "parameters must not be empty")
                for key, unit in params.items():
                    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key) or key in {"min", "max"}:
                        err(where, f"invalid parameter name: {key}")
                    if not isinstance(unit, str) or not unit.strip():
                        err(where, f"parameter unit missing: {key}")
                try:
                    arithmetic(row.get("expression"), {key: 1 for key in params})
                except CheckError as error:
                    # A valid division can be undefined at all-ones. Actual fixtures
                    # still reject division by zero for the supplied inputs.
                    if "ZeroDivisionError" not in str(error):
                        err(where, str(error))
    if ids["decisions"] != DECISION_IDS:
        err("decisions", "IDs must be exactly Q1..Q6")

    knowledge_rows = knowledge.get("knowledge", []) if isinstance(knowledge, dict) else []
    knowledge_ids = {row["id"] for row in knowledge_rows if isinstance(row, dict) and isinstance(row.get("id"), str)}
    if not knowledge_ids:
        err("knowledge", "no knowledge IDs found")
    declared_sources = set(strings(model.get("source_knowledge_ids"), "source_knowledge_ids", 1))
    if declared_sources - knowledge_ids:
        err("source_knowledge_ids", f"unknown evidence IDs: {sorted(declared_sources - knowledge_ids)}")

    def refs(row: dict[str, Any], field: str, target: set[str], where: str) -> None:
        value = row.get(field, [])
        values = value if isinstance(value, list) else [value]
        for ref in values:
            if isinstance(ref, str) and ref not in target:
                err(where, f"unknown {field} reference: {ref}")

    for name, rows in collections.items():
        for index, row in enumerate(rows):
            where = f"{name}[{index}]"
            if "evidence_ids" in row:
                refs(row, "evidence_ids", knowledge_ids, where)
                refs(row, "evidence_ids", declared_sources, where)
            for field, target in (("decision_ids", "decisions"), ("relation_ids", "relations"), ("unknown_ids", "unknowns")):
                if field in row:
                    refs(row, field, ids[target], where)
            if name == "relations":
                refs(row, "from", ids["variables"], where)
                refs(row, "to", ids["variables"], where)
                if "equation_id" in row:
                    refs(row, "equation_id", ids["equations"], where)
            if name == "decisions":
                refs(row, "actor", ids["actors"], where)
    return errors


def check_freeze(repo: Path, path: Path, required: bool = False) -> dict[str, Any]:
    if not path.exists():
        return {"status": "FAIL" if required else "NOT_PRESENT", "checked_files": 0,
                "errors": ["freeze manifest missing"] if required else [],
                "note": "A missing manifest is not evidence that inputs were frozen."}
    manifest = load_json(path)
    if not isinstance(manifest, dict) or not isinstance(manifest.get("files"), list) or not manifest["files"]:
        raise CheckError("freeze manifest needs a nonempty files array")
    errors: list[str] = []
    if manifest.get("candidate_existed_at_freeze") is not False:
        errors.append("candidate_existed_at_freeze must be false")
    seen: set[str] = set()
    for entry in manifest["files"]:
        if not isinstance(entry, dict):
            errors.append("freeze file entry must be an object")
            continue
        relative = entry.get("path")
        digest = entry.get("sha256")
        size = entry.get("bytes")
        if not isinstance(relative, str) or Path(relative).is_absolute():
            errors.append("freeze file path must be repository-relative")
            continue
        if relative in seen:
            errors.append(f"duplicate freeze path: {relative}")
        seen.add(relative)
        target = (repo / relative).resolve()
        try:
            target.relative_to(repo)
        except ValueError:
            errors.append(f"path outside repository: {relative}")
            continue
        if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
            errors.append(f"invalid SHA-256: {relative}")
            continue
        if type(size) is not int or size < 0:
            errors.append(f"invalid byte count: {relative}")
            continue
        try:
            payload = target.read_bytes()
        except OSError:
            errors.append(f"frozen file not readable: {relative}")
            continue
        if len(payload) != size:
            errors.append(f"byte count mismatch: {relative}")
        if hashlib.sha256(payload).hexdigest() != digest:
            errors.append(f"SHA-256 mismatch: {relative}")
    return {"status": "FAIL" if errors else "PASS", "checked_files": len(seen), "errors": errors,
            "note": "Checks current bytes against the manifest; chronology requires the separate freeze/run record."}


def check_fixtures(model: Any, cases: Any) -> list[dict[str, Any]]:
    if not isinstance(cases, dict) or not isinstance(cases.get("fixtures"), list) or not cases["fixtures"]:
        raise CheckError("fixture file must contain a nonempty fixtures array")
    raw_equations = model.get("equations", []) if isinstance(model, dict) else []
    equations = {row["id"]: row for row in raw_equations if isinstance(row, dict) and isinstance(row.get("id"), str)} if isinstance(raw_equations, list) else {}
    results: list[dict[str, Any]] = []
    for fixture in cases["fixtures"]:
        if not isinstance(fixture, dict):
            results.append({"id": "invalid", "status": "FAIL", "error": "fixture must be an object"})
            continue
        ident, equation_id = fixture.get("id"), fixture.get("equation_id")
        result: dict[str, Any] = {"id": ident, "equation_id": equation_id}
        equation = equations.get(equation_id) if isinstance(equation_id, str) else None
        if equation is None:
            result.update(status="UNSUPPORTED", error="required equation is missing")
        else:
            try:
                inputs = fixture["inputs"]
                params = equation["parameters"]
                if not isinstance(inputs, dict) or not isinstance(params, dict) or set(inputs) != set(params):
                    raise CheckError("equation parameters must match fixture input names exactly")
                actual = arithmetic(equation["expression"], inputs)
                expected = numeric(fixture["expected"])
                # Fixed tolerance, independent of candidate output.
                matched = math.isclose(actual, expected, rel_tol=1e-9, abs_tol=1e-9)
                result.update(status="PASS" if matched else "FAIL", actual=actual, expected=expected)
            except (KeyError, TypeError, CheckError) as error:
                result.update(status="FAIL", error=str(error))
        results.append(result)
    return results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[3])
    parser.add_argument("--model", type=Path, default=STUDY / "models/v0/model.json")
    parser.add_argument("--knowledge", type=Path, default=STUDY / "experiments/013/inputs/prior_knowledge.json")
    parser.add_argument("--cases", type=Path, default=STUDY / "evaluations/013_cases.json")
    parser.add_argument("--manifest", type=Path, default=STUDY / "experiments/013/freeze.json")
    parser.add_argument("--check-freeze-only", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    repo = args.repo_root.resolve()

    def local(path: Path) -> Path:
        return path if path.is_absolute() else repo / path

    report: dict[str, Any] = {
        "experiment_id": "013", "checker_version": "1.0", "overall_status": "FAIL",
        "scope": "format_references_freeze_and_public_synthetic_fixtures_only",
        "empirical_validation": "NOT_PERFORMED",
        "business_value_validation": "NOT_PERFORMED",
    }
    try:
        freeze = check_freeze(repo, local(args.manifest), required=True)
        report["freeze"] = freeze
        if args.check_freeze_only:
            passed = freeze["status"] == "PASS"
        else:
            model = load_json(local(args.model))
            knowledge = load_json(local(args.knowledge))
            cases = load_json(local(args.cases))
            errors = validate_model(model, knowledge)
            fixtures = check_fixtures(model, cases)
            report["structure"] = {"status": "FAIL" if errors else "PASS", "errors": errors}
            report["fixtures"] = fixtures
            report["fixture_summary"] = {status: sum(r["status"] == status for r in fixtures)
                                         for status in ("PASS", "FAIL", "UNSUPPORTED")}
            passed = not errors and all(row["status"] == "PASS" for row in fixtures) and freeze["status"] != "FAIL"
        report["overall_status"] = "PASS" if passed else "FAIL"
    except (OSError, ValueError, TypeError, RecursionError) as error:
        report["error"] = f"{type(error).__name__}: {error}"
        passed = False
    rendered = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    if args.output:
        destination = local(args.output)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
