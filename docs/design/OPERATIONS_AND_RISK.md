# Operations and risk controls

## Roles

| Decision | Accountable | Required reviewers |
|---|---|---|
| intended use / clinical claim | clinical safety lead | domain clinician, quality |
| dataset intake | data steward | legal/ethics, ML lead |
| model promotion | model owner | clinical reviewer, QA |
| ward template approval | nursing owner | medical, pharmacy, quality, privacy, IT |
| incident closure | safety officer | affected owners |

## Change control

Every release records code commit, model checksum, dataset version/checksums,
configuration, test evidence, reviewer, approval time, and rollback target.
Threshold, ontology, preprocessing, heatmap, or workflow-template changes require
new regression evidence; they are not presentation-only changes.

## Incident response

1. stop affected use and preserve logs/artifacts;
2. prevent further model/template promotion;
3. classify scope, affected versions/cases, and PHI exposure;
4. notify accountable clinical/privacy owners;
5. roll back or disable the affected component;
6. perform root-cause and corrective-action review;
7. re-release only after new evidence and explicit approval.

## Drift and monitoring

Monitor input rejection/abstention, site/device mix, positive rate, confidence
distribution, calibration samples, false-positive/false-negative review,
heatmap-quality failures, runtime, and user overrides. Thresholds and review
frequency are set in the deployment protocol, not improvised after results.

## Threats

Controls address malicious files, path traversal, oversized uploads, model/file
tampering, dependency compromise, unauthorized network exposure, secrets in
Git, PHI in logs, cross-patient artifact mix-up, stale orders, automation bias,
and heatmap overinterpretation. The dashboard is local-only; production requires
authentication, authorization, encryption, audit retention, and hospital IT
review.

## Clinical workflow sources

- WHO, *Medication Without Harm*: https://www.who.int/initiatives/medication-without-harm
- AHRQ, *Nurse Bedside Shift Report Implementation Handbook*:
  https://www.ahrq.gov/sites/default/files/wysiwyg/professionals/systems/hospital/engagingfamilies/strategy3/Strat3_Implement_Hndbook_508.pdf
- AHRQ TeamSTEPPS, *Handoff*:
  https://www.ahrq.gov/teamstepps-program/curriculum/communication/tools/handoff.html
- Joint Commission, *Right Patient, Right Care*:
  https://www.jointcommission.org/en-us/standards/national-performance-goals/right-patient-right-care

These sources support safety principles and adaptation methods. They do not
replace Thai law, professional standards, or the institution's approved policy.
