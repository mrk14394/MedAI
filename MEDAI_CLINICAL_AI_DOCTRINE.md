# MedAI Clinical AI Doctrine

Purpose:
This document is a practical doctrine for MedAI clinical AI development.
It is inspired by clinical AI safety guidance and patient safety papers, but it is not a rigid rulebook.

Use it like a field manual:

- Follow the principles.
- Adapt to the project context.
- Keep human clinical judgment central.
- Do not blindly obey any single document if real-world safety says otherwise.

Core belief:

MedAI is built to assist medical personnel, not replace doctors.

---

## Doctrine 1: Assist, Do Not Replace

MedAI must never present itself as the final decision-maker.

Allowed wording:

- AI-assisted finding
- suggested finding
- review advised
- clinician review required
- technical tuning recommended

Avoid wording:

- diagnosis confirmed
- tumor detected as final truth
- fracture diagnosed
- no disease guaranteed
- doctor not needed

Reason:

Medical AI output can influence care, but the accountability and clinical decision remain with qualified professionals.

---

## Doctrine 2: Know the Intended Use

Before using or showing any MedAI result, define what the system is meant to do.

Current intended use:

- Research prototype
- Case organization
- AI-assisted image review support
- Clinical review preparation
- Educational / experimental workflow

Not current intended use:

- Final diagnosis
- Autonomous medical decision-making
- Unsupervised hospital deployment
- Replacement for radiologist or clinician

---

## Doctrine 3: Human Review Is Required

Every output should assume human review.

Minimum safety statement:

```text
AI-assisted output only. Human clinical review is required.
```

This applies to:

- annotated images
- heatmaps
- reports
- clinical review packs
- confidence scores
- classifier outputs
- segmentation outputs in the future

---

## Doctrine 4: Evidence Before Trust

A model should not be trusted because it looks impressive.

Trust requires:

- expert ground truth
- sensitivity / specificity
- false negative rate
- false positive rate
- external validation
- failure mode review
- dataset leakage check
- bias check

Current MedAI status:

MedAI is not clinically validated yet.

---

## Doctrine 5: Monitor for Harm

AI systems can create patient safety risks if used incorrectly.

Possible MedAI risks:

- false negative: misses a real lesion or fracture
- false positive: overloads clinician with unnecessary review
- misleading heatmap
- overconfident confidence score
- poor generalization to new scanners/datasets
- data leakage during training/testing
- users trusting AI more than they should

Mitigation:

- review-needed labels
- attention stability flags
- clinical readiness grouping
- test runner
- expert review pack
- failure mode tracking

---

## Doctrine 6: Traceability Matters

Every AI output should be traceable.

For each run, keep:

- model path/version
- config snapshot
- threshold settings
- input folder
- output folder
- timestamp
- patient/session ID if available
- log file
- report file
- test summary

Why:

If an AI output is wrong, we need to know exactly how it was produced.

---

## Doctrine 7: Data Quality Is Safety

Bad data can make a good-looking model unsafe.

Check every dataset for:

- source
- license
- modality
- label format
- label quality
- train/test leakage
- duplicates
- screenshot artifacts
- text overlays
- missing negative cases
- class imbalance

Dataset rule:

Do not mix datasets into the main pipeline until they pass intake audit.

---

## Doctrine 8: Heatmap Is Not Proof

Explainability is useful but dangerous when over-trusted.

Heatmap can help answer:

- Where did the model focus?
- Is the attention stable?
- Is the model looking at the wrong region?

Heatmap cannot prove:

- the patient has tumor
- the patient has fracture
- the highlighted area is clinically meaningful

MedAI rule:

Confidence score and attention stability score must remain separate.

---

## Doctrine 9: Bias and Equity Must Be Considered

A model trained on one dataset may fail on another population, scanner, hospital, age group, anatomy view, or imaging protocol.

Future checks:

- dataset source distribution
- scanner/modality metadata
- age/sex/site if available
- external dataset performance
- subgroup error review

Current limitation:

MedAI does not yet have enough metadata for serious bias analysis.

---

## Doctrine 10: Privacy and Data Protection

Medical images can contain sensitive data.

Future requirements:

- DICOM anonymization
- metadata review
- remove patient identifiers
- avoid committing patient data to Git
- keep datasets outside the repository
- document data source and license

Git rule:

Never commit raw datasets, DICOM files, patient data, large zips, or outputs containing sensitive information.

---

## Doctrine 11: Governance Before Deployment

Before any real clinical use, MedAI would need governance.

Examples:

- who approves model updates
- who reviews errors
- who monitors safety
- who handles incident review
- who owns clinical responsibility
- what workflow is allowed
- what workflow is prohibited

Current status:

No clinical governance exists yet.

Therefore, MedAI remains a research prototype.

---

## Doctrine 12: Use Guidelines, But Keep Judgment

Guidelines and papers are tools, not chains.

Use them to:

- avoid obvious safety mistakes
- structure thinking
- communicate professionally
- prepare for expert review

Do not use them to:

- hide poor judgment
- overcomplicate simple engineering
- claim clinical readiness before validation
- replace local expert feedback

Principle:

Follow the evidence, but keep thinking.

---

## Practical Checklist Before Sharing Results

Before showing MedAI output to anyone outside the project:

- Confirm output says AI-assisted only.
- Confirm human review warning exists.
- Confirm no final diagnosis wording is used.
- Confirm source dataset is known.
- Confirm model/config/version is traceable.
- Confirm heatmap is described as visual aid only.
- Confirm confidence is not described as clinically calibrated.
- Confirm unclear cases are labeled review-needed.

---

## Current MedAI Doctrine Status

MedAI currently satisfies:

- assist-not-replace framing
- review-needed workflow
- traceable output folders
- test runner
- clinical review pack
- dataset intake inventory
- stage/capability documentation

MedAI still needs:

- expert ground truth
- clinical metrics
- bias review
- DICOM privacy workflow
- model calibration
- external validation
- governance process

---

## Sources Read for This Doctrine

Local PDFs reviewed:

- `ai-clinical-use-guide.pdf`
- `Patient_Safety_and_Artificial_Intelligence_in_Clin.pdf`
- `Artificial-Intelligence-AI-in-healthcare-and-research-1.pdf`

Key ideas taken:

- Clinicians remain accountable for AI-informed decisions.
- AI tools need intended-use clarity.
- Patient safety risks must be monitored.
- AI systems need traceability for incident review.
- Bias, privacy, validation, and governance matter.
- Safety evidence may lag behind AI adoption.

---


---

## Ethical Note: Hippocratic Layer

This note is not a legal or clinical oath for the engineering team.
It is a reminder that medical AI works near human vulnerability, uncertainty, and trust.

The Hippocratic tradition matters to MedAI because the same tool that can help can also harm if misused.
A model that helps identify a case for review can also create harm if people over-trust it, ignore uncertainty, or miss a false negative.

MedAI engineering pledge:

- Do not overclaim what the system can do.
- Do not hide uncertainty.
- Do not present AI output as final diagnosis.
- Do not let confidence scores replace clinical judgment.
- Do not let heatmaps become fake proof.
- Protect patient dignity and privacy.
- Make failure modes visible.
- Keep human review central.
- Build tools that reduce workload without reducing responsibility.
- Prefer honest limitation over impressive but unsafe claims.

Practical interpretation:

```text
First, do not make the clinician's work more dangerous.
Second, do not make the clinician's work harder without good reason.
Third, build only what can be reviewed, traced, and questioned.
```

This is the spirit layer above the technical roadmap.
It should guide decisions, but it should not replace evidence, expert review, or practical engineering judgment.

Sources added to the doctrine context:

- `tmc-04-09122565.pdf`
- `Hippocratic Oath.pdf`

Key idea taken:

A healing tool can become a harmful tool if used without humility, boundaries, and responsibility.


---

## One-line Doctrine

```text
MedAI assists clinical work; it does not replace clinical judgment.
```
