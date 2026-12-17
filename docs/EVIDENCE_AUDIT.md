# Evidence provenance audit

The repository separates assignment-explicit, assignment-inferred, and portfolio-added content in data/source_supported_facts.csv. This audit makes that distinction machine-checkable against the asserted RDF graph.

## Run

    pip install -r requirements.txt
    python src/audit_evidence.py
    pytest -q

To audit alternate files:

    python src/audit_evidence.py --ontology path/to/ontology.ttl --facts path/to/facts.csv

## What it verifies

- The traceability CSV has the expected columns.
- Required values are non-empty.
- Every row has an allowed support label.
- Predicates are restricted to the mapping implemented by the audit.
- Boolean and non-negative integer literals are parsed strictly.
- Each row can be translated into an RDF triple.
- Every traceability assertion is present in the Turtle graph.

## What it does not verify

The audit checks asserted triples only. It does not execute an OWL DL reasoner, validate the historical assignment against an external source, or establish that an inferred assignment scenario is biologically correct. The assignment-inferred label records how the reconstruction represents reported query outcomes; it is not a claim of independently verified measurements.

## Research integrity

See the existing assignment traceability notes. The repository README states that the original Protégé file was unavailable and that this is a portfolio reconstruction. This audit preserves those caveats. Provenance labels are metadata about the source basis, not scientific truth labels.
