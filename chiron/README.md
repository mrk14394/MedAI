# CHIRON medicine-ward workflow prototype

CHIRON is a local checklist, handover, and audit assistant. It does not diagnose,
prescribe, calculate doses, or authorize care. The included ward template is a
draft derived from one local workflow example and requires review by the
hospital's nursing, pharmacy, medical, quality, privacy, and IT owners.

Safety controls:

- verified orders and identity checks are hard stops for medication actions;
- patient-specific plans and approved hospital policy override the template;
- exceptions remain visible for handover and escalation;
- demo data must use pseudonyms and contain no direct identifiers;
- each completion requires a role and evidence note;
- outputs are workflow records, not medical advice.

Run the tests from the repository root:

```powershell
python -m unittest discover -s chiron/tests -v
```

The design rationale and source links are in
`docs/design/OPERATIONS_AND_RISK.md`.
