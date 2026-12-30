from pathlib import Path
import sys

from rdflib import Graph, Namespace, RDF

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from audit_traceability import DEFAULT_FACTS, DEFAULT_ONTOLOGY, audit_traceability

BOT = Namespace("https://minhajul-abedin-ai.github.io/botanical-knowledge-ontology#")


def test_all_traceability_claims_are_represented():
    graph = Graph().parse(DEFAULT_ONTOLOGY, format="turtle")
    report = audit_traceability(graph, DEFAULT_FACTS)
    assert report["errors"] == []
    assert report["checked"] > 0
    assert set(report["support_counts"]) == {"assignment-explicit", "assignment-inferred"}


def test_missing_claim_is_reported():
    graph = Graph().parse(DEFAULT_ONTOLOGY, format="turtle")
    graph.remove((BOT.Carrot_ind, RDF.type, BOT.RootVegetable))
    report = audit_traceability(graph, DEFAULT_FACTS)
    assert any("Carrot_ind" in error and "RootVegetable" in error for error in report["errors"])


def test_invalid_support_level_is_reported(tmp_path):
    facts = tmp_path / "facts.csv"
    facts.write_text(
        "subject,predicate,object,support_level,notes\n"
        "Carrot_ind,type,RootVegetable,unverified,fixture\n",
        encoding="utf-8",
    )
    report = audit_traceability(Graph(), facts)
    assert report["checked"] == 0
    assert "unsupported support_level" in report["errors"][0]


def test_blank_required_claim_fields_are_reported_not_raised(tmp_path):
    facts = tmp_path / "facts.csv"
    facts.write_text(
        "subject,predicate,object,support_level,notes\n"
        ",type,RootVegetable,assignment-explicit,fixture\n"
        "Carrot_ind,,RootVegetable,assignment-explicit,fixture\n"
        "Carrot_ind,type,,assignment-explicit,fixture\n",
        encoding="utf-8",
    )
    report = audit_traceability(Graph(), facts)
    assert report["checked"] == 0
    assert len(report["errors"]) == 3
    assert all("must be a non-empty string" in error for error in report["errors"])


def test_truncated_csv_row_is_processed_without_crashing(tmp_path):
    facts = tmp_path / "facts.csv"
    facts.write_text(
        "subject,predicate,object,support_level,notes\n"
        "Carrot_ind,type,RootVegetable,assignment-explicit\n",
        encoding="utf-8",
    )
    report = audit_traceability(Graph(), facts)
    # A missing optional notes cell is represented by None by DictReader;
    # the claim itself remains valid and is checked against the empty graph.
    assert report["checked"] == 1
    assert len(report["errors"]) == 1
    assert "claim not represented in ontology" in report["errors"][0]
