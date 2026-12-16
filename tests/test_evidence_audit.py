import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from rdflib import Graph

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from audit_evidence import audit, ONTOLOGY, FACTS

def test_repository_traceability_rows_match_asserted_graph():
    graph = Graph().parse(ONTOLOGY, format="turtle")
    assert audit(graph, FACTS) == []

def test_audit_rejects_traceability_fact_absent_from_graph():
    graph = Graph().parse(ONTOLOGY, format="turtle")
    with TemporaryDirectory() as directory:
        facts = Path(directory) / "facts.csv"
        facts.write_text("subject,predicate,object,support_level,notes\nCarrot_ind,hasColor,Purple,assignment-explicit,test fixture\n", encoding="utf-8")
        errors = audit(graph, facts)
    assert len(errors) == 1
    assert "absent from RDF graph" in errors[0]

def test_audit_rejects_unknown_support_level():
    graph = Graph().parse(ONTOLOGY, format="turtle")
    with TemporaryDirectory() as directory:
        facts = Path(directory) / "facts.csv"
        facts.write_text("subject,predicate,object,support_level,notes\nCarrot_ind,hasColor,Orange,unverified,test fixture\n", encoding="utf-8")
        errors = audit(graph, facts)
    assert len(errors) == 1
    assert "invalid support_level" in errors[0]
