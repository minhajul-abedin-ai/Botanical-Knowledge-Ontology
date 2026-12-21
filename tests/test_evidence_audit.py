import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from rdflib import Graph

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from audit_evidence import audit, ONTOLOGY, FACTS


def _audit_csv(graph, csv_text):
    with TemporaryDirectory() as directory:
        facts = Path(directory) / "facts.csv"
        facts.write_text(csv_text, encoding="utf-8")
        return audit(graph, facts)


def test_repository_traceability_rows_match_asserted_graph():
    graph = Graph().parse(ONTOLOGY, format="turtle")
    assert audit(graph, FACTS) == []


def test_audit_rejects_traceability_fact_absent_from_graph():
    graph = Graph().parse(ONTOLOGY, format="turtle")
    errors = _audit_csv(
        graph,
        "subject,predicate,object,support_level,notes\\n"
        "Carrot_ind,hasColor,Purple,assignment-explicit,test fixture\\n",
    )
    assert len(errors) == 1
    assert "absent from RDF graph" in errors[0]


def test_audit_rejects_unknown_support_level():
    graph = Graph().parse(ONTOLOGY, format="turtle")
    errors = _audit_csv(
        graph,
        "subject,predicate,object,support_level,notes\\n"
        "Carrot_ind,hasColor,Orange,unverified,test fixture\\n",
    )
    assert len(errors) == 1
    assert "invalid support_level" in errors[0]


def test_audit_rejects_empty_required_values():
    graph = Graph().parse(ONTOLOGY, format="turtle")
    errors = _audit_csv(
        graph,
        "subject,predicate,object,support_level,notes\\n"
        "Carrot_ind,hasColor,,assignment-explicit,test fixture\\n",
    )
    assert len(errors) == 1
    assert "empty required value" in errors[0]


def test_audit_rejects_unsupported_predicates():
    graph = Graph().parse(ONTOLOGY, format="turtle")
    errors = _audit_csv(
        graph,
        "subject,predicate,object,support_level,notes\\n"
        "Carrot_ind,arbitraryPredicate,Orange,assignment-explicit,test fixture\\n",
    )
    assert len(errors) == 1
    assert "unsupported predicate" in errors[0]


def test_audit_rejects_non_boolean_boolean_literal():
    graph = Graph().parse(ONTOLOGY, format="turtle")
    errors = _audit_csv(
        graph,
        "subject,predicate,object,support_level,notes\\n"
        "Carrot_ind,hasVitaminA,perhaps,assignment-explicit,test fixture\\n",
    )
    assert len(errors) == 1
    assert "true or false" in errors[0]


def test_audit_rejects_negative_nonnegative_integer_literal():
    graph = Graph().parse(ONTOLOGY, format="turtle")
    errors = _audit_csv(
        graph,
        "subject,predicate,object,support_level,notes\\n"
        "Carrot_ind,growthTimeDays,-1,assignment-explicit,test fixture\\n",
    )
    assert len(errors) == 1
    assert "non-negative" in errors[0]
