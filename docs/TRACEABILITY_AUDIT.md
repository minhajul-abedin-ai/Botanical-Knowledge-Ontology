# Assignment traceability audit

The repository keeps assignment-derived claims in `data/source_supported_facts.csv`
and the reconstructed RDF/OWL graph in `ontology/botanical_ontology.ttl`.
The audit checks that every CSV row has a recognised provenance label and that
the corresponding RDF triple is present in the graph.

## Run

From the repository root, after installing the existing dependencies:

```bash
python src/audit_traceability.py
pytest -q
```

Optional paths can be supplied:

```bash
python src/audit_traceability.py --facts data/source_supported_facts.csv \
  --ontology ontology/botanical_ontology.ttl
```

The JSON report includes the number of valid claims checked, counts by provenance
label, and any missing or malformed claims. Blank subject, predicate or object
fields and truncated CSV rows are reported as row-level validation errors rather
than causing an uncaught attribute error. The command exits non-zero if an issue
is found.

## Interpretation and limits

- `assignment-explicit` means the written assignment explicitly states the
  fact; it is not independent scientific verification.
- `assignment-inferred` means the fact is reconstructed from a reported
  assignment query outcome where the original numeric assertion was not
  preserved.
- A passing audit means the labelled claims are represented consistently in
  the current RDF graph. It does not establish that the assignment was correct,
  that an inferred claim is biologically true, or that the original OWL file
  has been recovered.
- No external data or LLM calls are used.

The script uses RDFLib already declared in `requirements.txt`; no dependency
change is required.
