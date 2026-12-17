"""Audit ontology assertions against the repository traceability CSV."""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

from rdflib import Graph, Literal, Namespace, OWL, RDF, RDFS, XSD

ROOT = Path(__file__).resolve().parents[1]
BOT = Namespace("https://minhajul-abedin-ai.github.io/botanical-knowledge-ontology#")
ONTOLOGY = ROOT / "ontology" / "botanical_ontology.ttl"
FACTS = ROOT / "data" / "source_supported_facts.csv"
ALLOWED_LEVELS = {"assignment-explicit", "assignment-inferred", "portfolio-added"}
ALLOWED_PREDICATES = {
    "type", "subClassOf", "disjointWith", "inverseOf",
    "hasVitaminA", "growthTimeDays", "hasColor",
}


def object_term(predicate: str, value: str):
    if predicate == "type" and value == "TransitiveObjectProperty":
        return OWL.TransitiveProperty
    if predicate == "hasVitaminA":
        if value.lower() not in {"true", "false"}:
            raise ValueError("hasVitaminA must be true or false")
        return Literal(value.lower() == "true", datatype=XSD.boolean)
    if predicate == "growthTimeDays":
        number = int(value)
        if number < 0:
            raise ValueError("growthTimeDays must be non-negative")
        return Literal(number, datatype=XSD.integer)
    if predicate == "hasColor":
        return Literal(value)
    return BOT[value]


def triple_for(row: dict):
    subject, predicate, obj = BOT[row["subject"]], row["predicate"], row["object"]
    if predicate == "type":
        return subject, RDF.type, object_term(predicate, obj)
    if predicate == "subClassOf":
        return subject, RDFS.subClassOf, BOT[obj]
    if predicate == "disjointWith":
        return subject, OWL.disjointWith, BOT[obj]
    if predicate == "inverseOf":
        return subject, OWL.inverseOf, BOT[obj]
    return subject, BOT[predicate], object_term(predicate, obj)


def audit(graph: Graph, facts_path: Path = FACTS) -> list[str]:
    errors = []
    with facts_path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        required = {"subject", "predicate", "object", "support_level", "notes"}
        if not required.issubset(reader.fieldnames or []):
            return ["Traceability CSV is missing required columns"]
        for line, row in enumerate(reader, start=2):
            missing = [field for field in required if not (row.get(field) or "").strip()]
            if missing:
                errors.append(f"Line {line}: empty required value(s): {', '.join(sorted(missing))}")
                continue
            level = row["support_level"].strip()
            if level not in ALLOWED_LEVELS:
                errors.append(f"Line {line}: invalid support_level {level!r}")
                continue
            predicate = row["predicate"].strip()
            if predicate not in ALLOWED_PREDICATES:
                errors.append(f"Line {line}: unsupported predicate {predicate!r}")
                continue
            try:
                triple = triple_for(row)
            except (KeyError, TypeError, ValueError) as exc:
                errors.append(f"Line {line}: cannot parse assertion: {exc}")
                continue
            present = triple in graph
            if predicate == "inverseOf":
                present = present or (triple[2], OWL.inverseOf, triple[0]) in graph
            if not present:
                errors.append(
                    f"Line {line}: traceability assertion is absent from RDF graph "
                    f"({row['subject']}, {predicate}, {row['object']}; {level})"
                )
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ontology", type=Path, default=ONTOLOGY)
    parser.add_argument("--facts", type=Path, default=FACTS)
    args = parser.parse_args()
    graph = Graph().parse(args.ontology, format="turtle")
    errors = audit(graph, args.facts)
    if errors:
        print("Evidence audit FAILED")
        for error in errors:
            print(f" - {error}")
        return 1
    print("Evidence audit PASSED: every traceability row maps to an asserted RDF triple.")
    print("Support labels are provenance metadata, not independent truth verification.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
