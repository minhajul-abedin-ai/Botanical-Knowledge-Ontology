"""Audit assignment-traceability CSV claims against the reconstructed RDF graph.

This checks representation consistency only. It does not independently verify the
truth of assignment statements or the biological correctness of inferred claims.
"""
from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

from rdflib import Graph, Literal, Namespace, OWL, RDF, RDFS, XSD

ROOT = Path(__file__).resolve().parents[1]
BOT = Namespace("https://minhajul-abedin-ai.github.io/botanical-knowledge-ontology#")
DEFAULT_FACTS = ROOT / "data" / "source_supported_facts.csv"
DEFAULT_ONTOLOGY = ROOT / "ontology" / "botanical_ontology.ttl"
REQUIRED_COLUMNS = {"subject", "predicate", "object", "support_level", "notes"}
SUPPORT_LEVELS = {"assignment-explicit", "assignment-inferred"}


def _required_text(row: dict[str, str], field: str) -> str:
    """Return a non-empty CSV field or raise a row-level validation error."""
    value = row.get(field)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")
    return value.strip()


def _term(value: str):
    value = value.strip()
    if not value:
        raise ValueError("empty RDF term")
    return BOT[value]


def claim_triple(row: dict[str, str]):
    subject = _term(_required_text(row, "subject"))
    predicate_name = _required_text(row, "predicate")
    obj_text = _required_text(row, "object")

    if predicate_name == "subClassOf":
        predicate, obj = RDFS.subClassOf, _term(obj_text)
    elif predicate_name == "type":
        predicate = RDF.type
        obj = OWL.TransitiveProperty if obj_text == "TransitiveObjectProperty" else _term(obj_text)
    elif predicate_name == "disjointWith":
        predicate, obj = OWL.disjointWith, _term(obj_text)
    elif predicate_name == "inverseOf":
        predicate, obj = OWL.inverseOf, _term(obj_text)
    else:
        predicate = _term(predicate_name)
        if predicate_name == "growthTimeDays":
            obj = Literal(int(obj_text), datatype=XSD.integer)
        elif predicate_name.startswith("hasVitamin"):
            if obj_text.lower() not in {"true", "false"}:
                raise ValueError(f"{predicate_name} must be true or false")
            obj = Literal(obj_text.lower() == "true", datatype=XSD.boolean)
        else:
            obj = Literal(obj_text) if predicate_name in {"hasColor", "hasOrigin", "hasTaste"} else _term(obj_text)
    return subject, predicate, obj


def audit_traceability(graph: Graph, facts_path: Path) -> dict:
    errors: list[str] = []
    counts: Counter[str] = Counter()
    checked = 0
    with facts_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames or not REQUIRED_COLUMNS.issubset(reader.fieldnames):
            return {"checked": 0, "support_counts": {}, "errors": ["CSV is missing required columns"]}
        for line_number, row in enumerate(reader, start=2):
            level = (row.get("support_level") or "").strip()
            if level not in SUPPORT_LEVELS:
                errors.append(f"line {line_number}: unsupported support_level {level!r}")
                continue
            counts[level] += 1
            try:
                triple = claim_triple(row)
            except (TypeError, ValueError) as exc:
                errors.append(f"line {line_number}: invalid claim: {exc}")
                continue
            checked += 1
            if triple not in graph:
                errors.append(
                    f"line {line_number}: claim not represented in ontology: "
                    f"{triple[0]} {triple[1]} {triple[2]}"
                )
    return {
        "checked": checked,
        "support_counts": dict(sorted(counts.items())),
        "errors": errors,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--facts", type=Path, default=DEFAULT_FACTS)
    parser.add_argument("--ontology", type=Path, default=DEFAULT_ONTOLOGY)
    args = parser.parse_args()
    graph = Graph().parse(args.ontology, format="turtle")
    report = audit_traceability(graph, args.facts)
    print(json.dumps(report, indent=2))
    return 1 if report["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
