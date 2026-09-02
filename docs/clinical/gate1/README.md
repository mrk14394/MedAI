# MedAI Gate 1 institutional submission pack

Document status: Controlled draft for institutional review
Version: 0.1
Date: 2026-09-02

This folder contains the formal Thai-English package used to request the people,
authorizations, independent cohort, and approved evaluation plans required for
MedAI Gate 1. It is a research-governance package. It is not evidence of ethics,
hospital, regulatory, or clinical approval.

## Files

| File | Primary recipient | Purpose |
|---|---|---|
| `GATE1_INSTITUTIONAL_SUBMISSION_PACK_TH_EN.md` | Hospital director, clinical PI, department head, EC/IRB, data controller, DPO, IT/security | Consolidated formal submission and protocol synopsis |
| `GATE1_REQUIRED_INFORMATION_FORM_TH_EN.md` | Project coordinator and institutional contacts | Fill-in form for all missing site-specific decisions and contacts |
| `generated/GATE1_INSTITUTIONAL_SUBMISSION_PACK_TH_EN.docx` | Institutional reviewers | Editable, styled submission copy |
| `generated/GATE1_INSTITUTIONAL_SUBMISSION_PACK_TH_EN.pdf` | Institutional reviewers | Fixed-layout review copy |
| `generated/GATE1_REQUIRED_INFORMATION_FORM_TH_EN.docx` | Project coordinator | Editable information-collection form |
| `generated/GATE1_REQUIRED_INFORMATION_FORM_TH_EN.pdf` | Project coordinator | Fixed-layout form |

## Required completion sequence

1. Replace every `[[PLACEHOLDER]]` with verified information or `N/A` plus a
   reason. Never infer a person's qualification, authorization, signature, or
   institutional decision.
2. Ask the proposed clinical PI to confirm the intended use, target population,
   clinical setting, inclusion/exclusion criteria, and stop rules.
3. Ask a qualified statistician or EC-approved methodologist to approve the
   sample-size and statistical-analysis plan.
4. Ask the institution to determine the applicable EC/IRB route, consent or
   waiver requirements, PDPA lawful basis, controller/processor roles, data-use
   agreement, retention, and deletion requirements.
5. Ask the data custodian, DPO/privacy officer, and IT/security owner to approve
   the extraction, de-identification, transfer, storage, access, audit, incident,
   and destruction controls.
6. Freeze the selected Gate 0 model, preprocessing, threshold, configuration,
   analysis code, checksums, and release manifest before the independent cohort
   is opened to the model-development team.
7. Record signed decisions and evidence paths in the Gate 1 checklist. A verbal
   agreement or an unsigned draft does not satisfy the gate.

## Recommended submission routing

1. Clinical PI / department head: scientific and clinical ownership.
2. Research office / EC or IRB: ethics route and consent-waiver determination.
3. Hospital director or delegated institutional authority: institutional
   permission and data-use authorization.
4. Data controller / medical records / PACS custodian: cohort feasibility and
   data extraction.
5. DPO or privacy office: PDPA and data-protection review.
6. IT and information-security owner: approved processing environment and
   security controls.
7. Qualified readers and adjudicator: reference-standard approval.
8. Statistician or approved methodologist: sample-size and SAP approval.

## Build the editable and PDF copies

From the repository root:

```powershell
python tools/build_gate1_documents.py
powershell -ExecutionPolicy Bypass -File tools/export_gate1_pdf.ps1
```

The build is deterministic for identical source text and generator versions.
The DOCX/PDF files are convenience renderings; the Markdown sources remain the
reviewable source of truth until the institution imports the package into its
own controlled-document system.

## Non-negotiable restrictions

- Do not include raw medical data, PHI, credentials, access tokens, restricted
  datasets, or re-identification keys in Git, email attachments, or external AI
  services.
- Do not process institutional data before written authorization and the EC/IRB
  determination required by that institution.
- Do not allow study output to alter diagnosis, treatment, discharge, or worklist
  priority outside a separately approved prospective protocol.
- Do not describe the candidate as clinically validated, approved, certified,
  registered, or suitable for routine care.
- Project members and software agents may draft documents but cannot approve or
  sign on behalf of clinicians, institutions, EC/IRB, DPO, IT, Thai FDA, or any
  conformity-assessment body.
