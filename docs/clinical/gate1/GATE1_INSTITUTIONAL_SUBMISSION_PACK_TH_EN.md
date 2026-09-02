# ชุดเอกสารเสนอขอความร่วมมือระดับสถาบันเพื่อเข้าสู่ MedAI Gate 1

# MedAI Gate 1 Institutional Collaboration and Authorization Submission Pack

**Document identifier:** MEDAI-G1-SUB-001
**Version:** 0.1
**Effective status:** Controlled draft for institutional review
**Issue date:** 2 September 2026
**Information classification:** Institutional review; this template contains no patient data
**Document owner:** MedAI Project Coordination Team
**Clinical owner:** [[CLINICAL_PI_NAME_TITLE — REQUIRED BEFORE APPROVAL]]

> **ข้อความควบคุมเอกสาร / Controlled-document notice**
>
> เอกสารนี้เป็นร่างเพื่อขอคำปรึกษาและการพิจารณาจากสถาบันเท่านั้น มิใช่หนังสือ
> อนุมัติจริยธรรม หนังสืออนุญาตใช้ข้อมูล การรับรองเครื่องมือแพทย์ หรือหลักฐานว่า
> ระบบผ่านการตรวจสอบเพื่อใช้งานทางคลินิก ช่อง `[[...]]` ทุกช่องต้องได้รับการ
> ตรวจสอบและกรอกโดยผู้มีอำนาจหรือผู้รับผิดชอบที่เหมาะสมก่อนลงนาม
>
> This package is a draft for institutional consultation and review only. It is
> not ethics approval, data-use authorization, medical-device clearance, or
> evidence that the system is validated for clinical care. Every `[[...]]`
> field must be completed and verified by an appropriately accountable person
> before signature.

---

## การควบคุมฉบับและการอนุมัติ / Version control and approval record

| Version | Date | Description | Author/preparer | Approval status |
|---|---|---|---|---|
| 0.1 | 2026-09-02 | Initial institutional submission draft | MedAI Project Coordination Team | Draft; not approved |
| [[VERSION]] | [[DATE]] | [[CHANGE_DESCRIPTION]] | [[AUTHOR]] | [[STATUS]] |

### ลำดับชั้นของเอกสาร / Document authority

1. กฎหมาย คำสั่ง และนโยบายของสถาบันที่ใช้บังคับมีอำนาจเหนือเอกสารฉบับนี้
2. ข้อกำหนดและมติของ EC/IRB, ผู้ควบคุมข้อมูล, DPO, IT/security และผู้มีอำนาจ
   ของสถาบันต้องถูกนำมารวมก่อนเริ่มใช้ข้อมูล
3. Protocol, statistical analysis plan, reference-standard plan และ artifact
   lock record ฉบับลงนามมีอำนาจเหนือร่างหรือสื่อประชาสัมพันธ์
4. การเปลี่ยน intended use, ประชากร, endpoint, threshold, model, preprocessing,
   UI หรือ workflow หลังการล็อกเป็น controlled change และอาจต้องทบทวนใหม่

---

<!-- PAGE BREAK -->

## ส่วนที่ 1 หนังสือนำส่งภาษาไทย / Part 1 Thai formal cover letter

**ที่:** [[LETTER_REFERENCE_NUMBER]]
**วันที่:** [[LETTER_DATE]]

**เรื่อง:** ขอความอนุเคราะห์พิจารณาความร่วมมือและอนุญาตดำเนินการประเมินย้อนหลัง
ระบบปัญญาประดิษฐ์ MedAI สำหรับช่วยทบทวนภาพรังสีข้อมือ

**เรียน:** [[HOSPITAL_DIRECTOR_OR_AUTHORIZED_OFFICIAL]]

**สำเนาเรียน:**

- [[HEAD_OF_RADIOLOGY_OR_ORTHOPAEDICS]]
- [[CHAIR_OR_SECRETARIAT_OF_EC_IRB]]
- [[DATA_CONTROLLER_OR_MEDICAL_RECORDS_OWNER]]
- [[DPO_OR_PRIVACY_OFFICER]]
- [[IT_SECURITY_OWNER]]

**สิ่งที่ส่งมาด้วย:**

1. บทสรุปโครงการและ protocol synopsis จำนวน 1 ฉบับ
2. ข้อกำหนดข้อมูล การคุ้มครองข้อมูล และการทำข้อมูลไม่ระบุตัวบุคคล จำนวน 1 ฉบับ
3. แผนจัดทำ reference standard และแผนวิเคราะห์สถิติ จำนวน 1 ฉบับ
4. แบบรวบรวมข้อมูลผู้รับผิดชอบและ checklist การอนุมัติ จำนวน 1 ฉบับ
5. หลักฐาน Gate 0 และ model lock record — **ส่งเพิ่มเติมเมื่อ Gate 0 ผ่านเท่านั้น**

ด้วยคณะผู้จัดทำโครงการ MedAI มีความประสงค์ขอความร่วมมือจาก
[[INSTITUTION_NAME]] เพื่อพิจารณาความเป็นไปได้ของการศึกษาย้อนหลังแบบ
independent retrospective diagnostic accuracy evaluation สำหรับระบบ MedAI
ซึ่งอยู่ในสถานะ **ซอฟต์แวร์เพื่อการวิจัย** ระบบที่เสนอจะทำงานแบบ offline และ
clinician-only เพื่อประเมินความสามารถในการช่วยระบุตำแหน่งที่สงสัยกระดูกหักจาก
ภาพรังสีข้อมือ โดยผลของระบบจะไม่ถูกใช้ในการวินิจฉัย รักษา จำหน่ายผู้ป่วย หรือ
เปลี่ยนลำดับการดูแลจริงในการศึกษาระยะนี้

โครงการมีวัตถุประสงค์เพื่อประเมินประสิทธิภาพบนข้อมูลจากสถาบันอิสระที่ระบบไม่เคย
ใช้ในการพัฒนา ภายใต้ protocol ที่กำหนดล่วงหน้า โมเดลและ threshold ที่ล็อกก่อน
เปิดข้อมูล การอ่านโดยผู้เชี่ยวชาญและกระบวนการ adjudication ที่สถาบันอนุมัติ
รวมถึงมาตรการคุ้มครองข้อมูลสุขภาพตามกฎหมายและนโยบายของสถาบัน

จึงใคร่ขอความอนุเคราะห์ให้สถาบันพิจารณา:

1. แต่งตั้งหรือรับรองหัวหน้าโครงการวิจัยทางคลินิกและผู้ประสานงานของสถาบัน
2. อนุญาตให้ทำ feasibility query เฉพาะจำนวนรวม โดยยังไม่ส่งออกข้อมูลรายบุคคล
3. กำหนดช่องทางพิจารณาของ EC/IRB และการขอความยินยอมหรือยกเว้นความยินยอม
4. พิจารณาฐานการประมวลผลข้อมูล บทบาทผู้ควบคุม/ผู้ประมวลผลข้อมูล DUA และ
   เงื่อนไขตาม PDPA
5. แต่งตั้งผู้ดูแลข้อมูล DPO/privacy และ IT/security เพื่ออนุมัติวิธีสกัดข้อมูล
   ทำข้อมูลไม่ระบุตัวบุคคล ส่งต่อ จัดเก็บ เข้าถึง ตรวจสอบเหตุการณ์ และทำลายข้อมูล
6. เสนอชื่อผู้เชี่ยวชาญสำหรับการอ่านอิสระและ adjudication
7. พิจารณาและอนุมัติ reference-standard plan กับ statistical analysis plan
8. อนุญาตการศึกษาหลังเงื่อนไขและเอกสารที่เกี่ยวข้องครบถ้วนเป็นลายลักษณ์อักษร

คณะผู้จัดทำยืนยันว่าจะไม่นำข้อมูลผู้ป่วยออกจากระบบที่สถาบันอนุมัติก่อนมีหนังสือ
อนุญาต จะไม่ใส่ข้อมูลสุขภาพที่ระบุตัวบุคคลลงใน Git, public cloud, email หรือ
บริการ AI ภายนอก และจะหยุดดำเนินการทันทีเมื่อมีเหตุสงสัยเรื่องความลับ ความถูกต้อง
ของการจับคู่ผู้ป่วย ความเสียหายต่อผู้ป่วย หรือการเบี่ยงเบนจาก protocol

จึงเรียนมาเพื่อโปรดพิจารณา หากเห็นสมควรขอความอนุเคราะห์มอบหมายผู้ประสานงาน
เพื่อร่วมกำหนดขอบเขตและเอกสารตามข้อกำหนดของสถาบันต่อไป

ขอแสดงความนับถือ


ลงชื่อ ______________________________________
([[PROJECT_LEAD_NAME_TITLE]])
ผู้ประสานงานโครงการ MedAI
โทรศัพท์: [[PHONE]]
อีเมล: [[EMAIL]]

**รับรองโดยหัวหน้าโครงการวิจัยทางคลินิกเมื่อได้รับการแต่งตั้ง**

ลงชื่อ ______________________________________
([[CLINICAL_PI_NAME_TITLE]])
[[DEPARTMENT_AND_INSTITUTION]]
วันที่ [[DATE]]

---

<!-- PAGE BREAK -->

## Part 2 English formal cover letter

**Reference:** [[LETTER_REFERENCE_NUMBER]]
**Date:** [[LETTER_DATE]]

**Subject:** Request for institutional collaboration and authorization for an
independent retrospective evaluation of MedAI for clinician review of wrist
radiographs

**To:** [[HOSPITAL_DIRECTOR_OR_AUTHORIZED_OFFICIAL]]

**Copied to:** [[DEPARTMENT_HEAD]], [[EC_IRB]], [[DATA_CONTROLLER]],
[[DPO_PRIVACY]], and [[IT_SECURITY]]

Dear [[TITLE_AND_NAME]],

The MedAI project team respectfully requests that [[INSTITUTION_NAME]] consider
collaboration in an independent retrospective diagnostic-accuracy evaluation of
MedAI, a research-stage artificial-intelligence system intended to assist
qualified clinicians in reviewing wrist radiographs for suspected fracture
localization.

The proposed Gate 1 activity is strictly retrospective and offline. The system
will not alter clinical diagnosis, treatment, discharge, reporting, or worklist
priority. The institutional cohort must remain unopened to the model-development
team until the model, preprocessing, thresholds, configuration, and analysis
code have been frozen and independently recorded. No patient-level data will be
processed before the institution has issued the required written authorizations
and its EC/IRB has made the applicable review and consent-waiver determinations.

We request that the institution consider:

1. designating a clinical principal investigator and institutional coordinator;
2. permitting an aggregate-only cohort feasibility query;
3. determining the EC/IRB, consent/waiver, PDPA, DUA, and regulatory pathways;
4. designating accountable data, privacy, and IT/security owners;
5. authorizing an approved de-identification and processing environment;
6. nominating qualified independent readers and an adjudicator;
7. reviewing and approving the reference-standard and statistical-analysis
   plans; and
8. authorizing the study only after all applicable conditions are documented.

The MedAI team will not place identifiable health data, credentials, restricted
datasets, or re-identification keys in source control, public cloud services,
email attachments, or external AI services. The team will follow institutional
stop instructions and will suspend processing for suspected confidentiality,
patient-matching, artifact-integrity, protocol, or safety failures.

This submission does not request authorization for routine clinical use. Any
future prospective shadow evaluation, clinical deployment, or medical-device
pathway will require separate review and authorization.

Yours faithfully,


Signature ______________________________________
[[PROJECT_LEAD_NAME_TITLE]]
MedAI Project Coordinator
[[CONTACT_INFORMATION]]

Clinical PI endorsement, when appointed:

Signature ______________________________________
[[CLINICAL_PI_NAME_TITLE]]
[[DEPARTMENT_AND_INSTITUTION]]
Date [[DATE]]

---

<!-- PAGE BREAK -->

## ส่วนที่ 3 บทสรุปเพื่อการตัดสินใจ / Part 3 Executive decision brief

### 3.1 ชื่อโครงการ / Proposed study title

**Thai:** การประเมินความถูกต้องเชิงวินิจฉัยแบบย้อนหลังและเป็นอิสระของระบบ
MedAI สำหรับช่วยผู้เชี่ยวชาญทบทวนภาพรังสีข้อมือเพื่อค้นหาและระบุตำแหน่งที่สงสัย
กระดูกหัก

**English:** Independent Retrospective Diagnostic-Accuracy Evaluation of MedAI
as a Clinician-Only Second-Reader Aid for Suspected Fracture Detection and
Localization on Wrist Radiographs

### 3.2 สถานะปัจจุบัน / Current status at issue

| Item | Status on 2026-09-02 | Required evidence before Gate 1 |
|---|---|---|
| Anatomy candidate training | Gate 0 in progress | Completed locked source-specific evaluation and signed selection/rejection record |
| Clinical claim | None | Frozen research intended-use statement approved by clinical PI |
| Institutional cohort | Not yet authorized | Written authorization and approved cohort manifest process |
| Reference standard | Draft requirements only | Approved reader, blinding, annotation, and adjudication plan |
| Statistical analysis | Draft requirements only | Signed SAP and sample-size justification |
| Ethics/privacy/IT | Not yet institutionally determined | Required EC/IRB, PDPA, DUA, DPO, data-custodian, and IT/security records |
| Routine clinical use | Prohibited | Not part of Gate 1 |

The status table must be updated from verified evidence before submission. A
model that fails Gate 0 cannot be inserted into this study merely to preserve a
schedule.

### 3.3 Requested institutional decisions

| Decision | Accountable institutional role | Requested written output |
|---|---|---|
| Scientific/clinical ownership | Clinical PI and department head | Named PI, accepted scope, and safety accountabilities |
| Feasibility | PACS/records custodian | Aggregate counts and data availability only |
| Ethics | EC/IRB | Review route, protocol decision, and consent/waiver decision |
| Data governance | Institutional authority/data controller | Data-use authorization and controller/processor determination |
| Privacy | DPO/privacy office | PDPA basis, minimization, access, retention, deletion, and incident requirements |
| Technical environment | IT/security | Approved host, network, authentication, encryption, logging, backup, and disposal controls |
| Reference standard | Clinical PI/readers | Reader qualifications, blinding, annotation, and adjudication plan |
| Statistics | Statistician/methodologist | Sample-size justification, endpoints, CI methods, subgroup and missing-data plan |
| Regulatory route | Regulatory/quality owner | Thai SaMD screening and next-step advice; no self-classification |

### 3.4 Gate 1 decision rule

Gate 1 is passed only when all of the following are recorded:

- the intended use and protocol are frozen and approved by the accountable
  clinical owner;
- an independent institutional cohort is authorized in writing;
- the reference-standard and statistical plans are approved;
- the model, preprocessing, configuration, threshold, analysis code, and hashes
  are locked before exposure to the independent cohort.

Gate 1 means **ready to begin independent retrospective evaluation**. It does
not mean the evaluation is complete, the system is clinically validated, or the
system may influence patient care.

---

<!-- PAGE BREAK -->

## ส่วนที่ 4 Protocol synopsis

### 4.1 Administrative information

| Field | Controlled value |
|---|---|
| Protocol identifier | MEDAI-WRIST-RETRO-001 |
| Protocol version/date | [[VERSION_AND_DATE]] |
| Sponsor/institutional owner | [[SPONSOR_OR_INSTITUTIONAL_OWNER]] |
| Clinical PI | [[CLINICAL_PI_NAME_QUALIFICATIONS]] |
| Study site(s) | [[STUDY_SITES]] |
| Funding and conflicts of interest | [[FUNDING_AND_CONFLICTS]] |
| Registration/preregistration record | [[REGISTRY_OR_OSF_RECORD_IF_APPROVED]] |
| EC/IRB record | [[EC_IRB_PROTOCOL_NUMBER_AND_STATUS]] |
| Data-use authorization | [[DUA_OR_AUTHORIZATION_REFERENCE]] |
| Planned study period | [[START_AND_END_DATES]] |

### 4.2 Background and rationale

Fractures may be subtle on plain radiographs, and performance may vary by age,
projection, anatomy coverage, image quality, acquisition device, casts,
implants, and disease prevalence. Internal or public-dataset results do not
establish performance at an independent institution. The proposed study is
therefore designed to estimate locked-system performance on an independent,
representative retrospective cohort using a predefined clinical reference
standard and analysis plan.

The study is an analytical and clinical-evidence activity. It is not model
training, threshold tuning, retrospective cherry-picking, or clinical
deployment. The institutional cohort will not be used to select weights,
thresholds, preprocessing, post-processing, or intended-use wording.

### 4.3 Primary objective

To estimate the study-level sensitivity of the locked MedAI system for the
predefined target condition on an independent cohort of eligible wrist
radiograph studies, together with a two-sided 95% confidence interval, at the
threshold locked before cohort access.

**Final target-condition wording:** [[TARGET_CONDITION_PRECISE_DEFINITION]]

### 4.4 Secondary objectives

1. Estimate study-level specificity, PPV, NPV, AUROC, AUPRC, abstention rate,
   invalid-input rate, and processing latency with confidence intervals where
   appropriate.
2. Evaluate localization performance using the approved lesion annotation and
   matching rule, including lesion sensitivity and false-positive marks per
   image; mAP/IoU may be reported as technical secondary outcomes.
3. Assess calibration and clinically relevant error slices.
4. Describe false negatives, false positives, abstentions, unsupported inputs,
   and critical failure modes through blinded clinician review.
5. If approved as exploratory only, simulate the effect of AI scores on
   worklist ordering without changing the real worklist or patient care.

### 4.5 Formal intended-use statement — provisional until signed

MedAI is proposed for offline research evaluation as a clinician-only second
reader that analyzes eligible [[MODALITY]] wrist radiographs from
[[TARGET_POPULATION]] in [[CLINICAL_SETTING]] and highlights image regions that
may contain [[TARGET_CONDITION]]. The output is advisory research information
reviewed by a qualified clinician. It does not issue a final diagnosis, exclude
fracture, recommend treatment, replace required views or clinical assessment,
or act without human review.

**Approved intended-use wording:** [[CLINICAL_PI_APPROVED_TEXT]]

### 4.6 Explicit non-intended uses

The Gate 1 system is not intended for:

- autonomous diagnosis, autonomous triage, treatment recommendation, discharge,
  or replacement of a qualified reader;
- CT, MRI, ultrasound, photographs, scanned reports, or non-radiographic inputs;
- anatomies, views, age groups, acquisition conditions, or clinical settings not
  explicitly included in the signed protocol;
- use as a rule-out test unless the protocol separately defines and validates
  that claim;
- retrospective modification of the threshold or selective removal of difficult
  cases after AI outputs are known;
- routine care, public self-diagnosis, emergency routing, billing, or regulatory
  claims;
- transfer of identifiable images or reports to Git, email, public cloud, or
  external AI systems.

### 4.7 Study design

Single- or multi-site independent retrospective diagnostic-accuracy study using
consecutive eligible examinations or a sampling method justified before
outcome/AI review. The preferred design uses all consecutive eligible studies
within a fixed date interval. If case-control enrichment is necessary for reader
workload, prevalence-dependent measures must be calculated on an un-enriched
representative sample or reported with appropriate limitations.

The index test is the fully locked MedAI system. The primary reference standard
is the adjudicated clinical interpretation defined below. The study will follow
the institutionally approved protocol and will be reported with applicable
CLAIM and STARD-AI items.

### 4.8 Target population and setting

| Required definition | Approved value |
|---|---|
| Care setting | [[EMERGENCY_OUTPATIENT_INPATIENT_OR_MIX]] |
| Age range | [[AGE_RANGE]] |
| Paediatric/adult status | [[POPULATION_STATUS]] |
| Date interval | [[DATE_INTERVAL]] |
| Referral/ordering context | [[REFERRAL_CONTEXT]] |
| Accepted wrist views | [[ACCEPTED_VIEWS]] |
| Required number of views | [[REQUIRED_VIEW_SET]] |
| Device/site boundaries | [[DEVICE_SITE_BOUNDARIES]] |
| Target prevalence estimate | [[PREVALENCE_AND_SOURCE]] |

If paediatric cases are included, the protocol must address the population's
additional ethical considerations, age-appropriate subgrouping, growth plates,
and age-related spectrum differences. Public GRAZ training evidence must not be
used to assume performance at the participating institution.

### 4.9 Inclusion criteria

Final criteria must be approved before the cohort is extracted. Recommended
structure:

1. consecutive patients within the approved age range and date interval;
2. a wrist radiograph study acquired for suspected injury or the approved
   clinical indication;
3. at least the required approved projection set;
4. images available in a supported DICOM transfer syntax or approved lossless
   research format;
5. sufficient reference-standard evidence under the approved plan;
6. no patient/study overlap with any MedAI development, validation, or test set.

**Approved inclusion criteria:** [[SIGNED_INCLUSION_CRITERIA]]

### 4.10 Exclusion criteria

Exclusions must be ascertainable without reviewing the AI result. Recommended
structure:

1. non-wrist or unsupported modality;
2. duplicate export or repeated copy of the same acquisition, handled according
   to the predeclared repeat-study rule;
3. missing required view(s) if the intended use requires a complete view set;
4. corrupted/unreadable objects that cannot be processed after the predefined
   recovery procedure;
5. prior inclusion of the same patient encounter where the unit of analysis
   would be duplicated;
6. absence of sufficient reference-standard evidence, reported with counts and
   reasons.

Casts, implants, poor image quality, uncommon fracture patterns, and difficult
cases should ordinarily be retained and analyzed as predefined subgroups unless
the signed intended use explicitly excludes them. They may not be removed after
model performance is observed.

**Approved exclusion criteria:** [[SIGNED_EXCLUSION_CRITERIA]]

### 4.11 Unit of analysis and clustering

The primary unit is [[PRIMARY_UNIT]]. The protocol must define handling of:

- multiple images within a study;
- bilateral examinations;
- multiple studies from one patient;
- multiple fracture lesions within one image;
- repeat imaging and follow-up studies;
- correlated observations in confidence intervals and statistical models.

No image-level metric may be presented as patient-level performance.

### 4.12 Index test and artifact lock

Before cohort access, an independent custodian will record:

| Locked artifact | Required record |
|---|---|
| Model weights | Identifier, SHA-256, file size, creation provenance |
| Source code | Git commit and clean-build evidence |
| Preprocessing | Versioned configuration, supported inputs, hash |
| Decision threshold | Exact value(s), source of selection, no site-data tuning |
| Post-processing | NMS/localization/aggregation rules and versions |
| Runtime | OS, hardware, driver, dependency lock or container digest |
| Analysis code | Version, hash, endpoint implementation tests |
| Dataset manifest | Pseudonymous IDs, split rules, hash, access owner |
| Output schema | Versioned fields, error and abstention codes |

The independent site cohort may not be used for model retraining or threshold
selection. Any required model or pipeline change invalidates the lock and must
be handled as a protocol-controlled revision before rerunning affected analyses.

### 4.13 Reference standard

The preferred reference standard comprises two qualified, independent readers
who perform the primary review blinded to the AI result and to each other's
assessment, followed by adjudication of disagreements by a third qualified
reader. Reader specialties, experience, training, information available, and
adjudication rules must be approved and recorded.

Where available, relevant CT, MRI, operative findings, follow-up imaging, and
documented clinical follow-up may inform the adjudicated standard according to
a rule written before review. A routine radiology report alone may support
feasibility labeling but should not automatically be treated as an infallible
reference standard, particularly when the study seeks to characterize missed or
subtle fractures.

For localization claims, readers will mark each target lesion using
[[ANNOTATION_FORMAT]] and record fracture type/site according to
[[APPROVED_ONTOLOGY]]. The lesion-matching rule and handling of multiple lesions
must be declared before AI output is unblinded.

### 4.14 Reader workflow

1. Train readers on the case-report form and annotation tool using cases outside
   the evaluation cohort.
2. Confirm reader identity, role, qualification, conflict, and training record.
3. Present cases in a randomized or otherwise unbiased sequence.
4. Capture independent primary interpretations before adjudication.
5. Keep AI output concealed during reference-standard formation.
6. Resolve disagreements using the signed adjudication rule.
7. Preserve original readings and the adjudicated result in an immutable audit
   record; never overwrite disagreement history.
8. Conduct AI error review only after the primary reference standard is locked.

### 4.15 Endpoints

**Primary endpoint:** study-level sensitivity for
[[TARGET_CONDITION_PRECISE_DEFINITION]] at the locked threshold, with a two-sided
95% confidence interval.

**Primary success criterion:** [[PREDECLARED_CRITERION_AND_JUSTIFICATION]]

The success criterion must be clinically justified and approved before cohort
access. It must not be selected after observing the result and must not be copied
from an unmatched public benchmark.

**Secondary endpoints:**

- specificity, PPV, NPV, AUROC and AUPRC;
- false-positive marks per image and lesion/localization sensitivity;
- calibration slope/intercept and Brier score where appropriate;
- abstention, unsupported-input, corrupt-input, and processing-failure rates;
- latency distribution on the approved deployment-class hardware;
- performance by predefined subgroups and acquisition conditions;
- failure taxonomy and clinician-rated localization usefulness.

### 4.16 Sample-size justification

The sample size will be approved by [[STATISTICIAN_OR_METHODOLOGIST]] before
cohort extraction. It will be based on the primary endpoint, expected target
prevalence, anticipated sensitivity, desired confidence-interval half-width,
finite-population considerations where applicable, and clustering from repeated
studies or multiple images.

For planning only, the number of positive and negative units may be estimated
separately using a binomial-proportion precision approach and then increased for
non-evaluable cases and clustering. The final calculation, assumptions,
software, code, and version must be attached. No fixed sample size in this draft
constitutes statistical approval.

| Parameter | Approved value/source |
|---|---|
| Expected sensitivity | [[VALUE_AND_SOURCE]] |
| Expected specificity | [[VALUE_AND_SOURCE]] |
| Target prevalence | [[VALUE_AND_SOURCE]] |
| CI method and width | [[METHOD_AND_WIDTH]] |
| Positive units required | [[N_POSITIVE]] |
| Negative units required | [[N_NEGATIVE]] |
| Inflation for exclusions/clustering | [[INFLATION]] |
| Final cohort target | [[FINAL_N]] |
| Calculation artifact | [[FILE_HASH_AND_OWNER]] |

### 4.17 Statistical analysis plan

1. Analyze all eligible units according to the locked manifest and document all
   exclusions with predeclared reasons.
2. Calculate the primary endpoint at the exact locked threshold. Do not optimize
   it on the institutional cohort.
3. Report numerator, denominator, point estimate, and two-sided 95% confidence
   interval for sensitivity and specificity. The approved CI method is
   [[CI_METHOD]].
4. Report PPV/NPV with the observed cohort prevalence and state limitations if
   enrichment or sampling alters prevalence.
5. Report AUROC/AUPRC with confidence intervals using [[APPROVED_METHOD]].
6. Address patient/study/image clustering using [[CLUSTERING_METHOD]].
7. Treat technical failures and abstentions according to the predefined policy;
   report a sensitivity analysis that counts clinically relevant failures as
   test failures where appropriate.
8. Report missing fields, non-evaluable reference standards, and exclusions.
9. Analyze all predefined subgroups with denominators and uncertainty; avoid
   unsupported superiority claims from underpowered slices.
10. Perform no unplanned threshold search on the locked cohort. Exploratory
    analyses must be labeled and cannot replace the primary result.
11. Correct or contextualize multiple comparisons for confirmatory secondary
    hypotheses using [[MULTIPLICITY_PLAN]].
12. Preserve a machine-readable results file, analysis log, software versions,
    random seeds, checksums, and a signed final report.

### 4.18 Prespecified subgroup and error analysis

Subject to availability and institutional approval:

- age bands and paediatric/adult groups;
- sex as recorded and legally permitted for analysis;
- laterality and projection/view;
- site, acquisition device/manufacturer, detector type, and transfer syntax;
- image quality, positioning, exposure, cropping, and artifacts;
- cast/splint, implant/hardware, prior surgery, and osteopenia where reliably
  available;
- fracture site/type, displacement, multiplicity, and subtle/occult appearance;
- normal mimics, growth plates, accessory ossicles, and chronic/healing injury;
- prevalence/time-period drift;
- unsupported input, abstention, and runtime failure.

Subgroup definitions must be frozen before unblinding. Small subgroups are
descriptive and must include uncertainty and limitations.

### 4.19 Missing data and non-evaluable cases

The cohort manifest will retain every screened unit and its disposition.
Missingness will be summarized by field and outcome where permitted. The study
will not impute the reference-standard outcome unless a signed method justifies
it. Technical failures, missing required views, and reference-standard failures
will be reported separately and included in prespecified worst-case or
sensitivity analyses where clinically relevant.

### 4.20 Protocol deviations

Every deviation must record date/time, affected cases/artifacts, reason,
discoverer, safety/privacy impact, corrective action, and disposition. Changes
to model, threshold, data eligibility, reference standard, endpoints, or
analysis after cohort access require PI/statistical review and, where required,
EC/IRB or institutional approval. Deviations may not be hidden by regenerating a
clean report.

---

<!-- PAGE BREAK -->

## ส่วนที่ 5 ข้อกำหนดข้อมูลและการคุ้มครองข้อมูล / Part 5 Data and privacy specification

### 5.1 Data-minimization principle

Only fields necessary for eligibility, grouping, reference-standard formation,
predefined subgroup analysis, and reproducibility may be exported. Direct
identifiers, free-text not required by protocol, credentials, and unrelated
medical history are prohibited. The institution decides the lawful basis,
controller/processor roles, retention, and transfer conditions.

An aggregate-only feasibility query should precede patient-level extraction.
Counts must not expose small cells if institutional policy prohibits them.

### 5.2 Requested data elements

| Category | Minimum requested element | Purpose | Treatment |
|---|---|---|---|
| Study key | Site-generated pseudonymous study ID | Link images/labels without direct identity | Required; mapping retained only by authorized site custodian |
| Patient grouping | Site-generated pseudonymous patient ID | Prevent patient overlap and account for repeats | Required; no MRN/HN exported |
| Imaging | Original approved DICOM objects | Preserve pixel fidelity and acquisition metadata needed by protocol | De-identify and validate before research access |
| View/laterality | Standard DICOM fields or verified derived labels | Eligibility and subgroup analysis | Retain only approved fields |
| Timing | Shifted date or approved time period | Temporal separation/drift | No direct date unless specifically authorized |
| Demographics | Age or age band; sex only if approved | Prespecified subgroup analysis | Minimize/coarsen per privacy plan |
| Device | Manufacturer/model or approved category | Device-domain analysis | Retain only if approved and non-identifying under site policy |
| Clinical indication | Coded/minimized indication | Spectrum characterization | Prefer controlled codes over free text |
| Reference evidence | Reader labels, adjudication, approved report/follow-up evidence | Reference standard | Separate controlled table; no identifiers |
| Outcome metadata | Eligibility, missingness, failure codes | Transparent cohort flow | Required |

### 5.3 Prohibited data in the research export

- patient name, HN/MRN, national identifier, address, telephone, email;
- exact birth date unless specifically authorized and necessary;
- unshifted dates/times unless specifically authorized and necessary;
- clinician names, staff IDs, institution identifiers where removal is required;
- accession numbers or UIDs that permit direct linkage to clinical systems;
- private DICOM tags not explicitly reviewed as safe;
- facial photographs or unrelated imaging;
- raw free-text reports unless specifically authorized and processed under the
  approved minimization/redaction plan;
- re-identification mapping keys in the same environment as the research data;
- credentials, API keys, PACS passwords, VPN profiles, or security secrets.

### 5.4 DICOM de-identification specification

The site-approved process should implement and document the DICOM PS3.15 Basic
Application Level Confidentiality Profile and the options required for the
cohort. The exact tool/version, action table, UID-remapping behavior, transfer
syntaxes, private-tag policy, and validation evidence must be retained.

At minimum, the workflow must:

1. remove or replace direct and indirect identifying attributes according to
   the approved profile;
2. replace UIDs consistently while preserving study/series relationships needed
   for analysis;
3. remove or review private attributes and file-meta information;
4. inspect overlays, graphics, annotations, and burned-in pixel text;
5. apply Clean Pixel Data or a documented equivalent when identifying pixel
   text is present;
6. set appropriate de-identification indicators/method fields;
7. verify a representative sample manually and test the full export
   automatically for prohibited tags and text;
8. keep the re-identification mapping, if any, under a separate authorized site
   custodian and never disclose it to the model-development team;
9. record input/output counts, hashes, failures, tool version, operator, and
   timestamp;
10. stop the transfer if any suspected identifier or cross-patient association
    is found.

DICOM attribute de-identification does not by itself guarantee that the entire
information object is anonymous. The institution must assess contextual and
re-identification risk, including pixel content and free text.

### 5.5 Processing-location options

Preferred order:

1. **On-premises processing:** de-identified data remain within the hospital's
   approved network and host; only approved aggregate results leave the site.
2. **Institution-approved research environment:** encrypted, access-controlled,
   audited environment governed by the institution and DUA.
3. **Cross-institution transfer:** only under explicit written authorization,
   approved transfer channel, documented controller/processor roles, and DUA.

Public cloud, personal cloud drives, public notebooks, Git repositories,
consumer file-sharing services, and external AI services are not approved by
this template.

### 5.6 Access control and audit

| Control | Required decision/evidence |
|---|---|
| Named-user access | [[AUTHORIZED_ROLE_LIST_AND_APPROVER]] |
| Authentication | [[INSTITUTIONAL_ACCOUNT_MFA_OR_EQUIVALENT]] |
| Least privilege | Separate data custodian, reader, analyst, and release roles |
| Audit events | Login, export, read, write, delete, model execution, configuration, result publication |
| Log protection | Append-only or equivalent integrity control; restricted access |
| Review cadence | [[LOG_REVIEW_OWNER_AND_FREQUENCY]] |
| Encryption at rest/in transit | [[APPROVED_TECHNOLOGY_AND_KEY_OWNER]] |
| Removable media | Prohibited unless explicitly authorized and encrypted |
| Remote access | [[APPROVED_OR_PROHIBITED_METHOD]] |

### 5.7 Retention, return, and destruction

The institution will specify the retention period and whether data are returned,
destroyed, or retained in an approved archive. At study closure or authorization
withdrawal, the accountable custodian will verify destruction of working copies,
temporary files, caches, derived images, backups according to policy, and any
unapproved copies. Aggregate results and non-identifying audit records may be
retained only as authorized.

**Approved retention period:** [[RETENTION_PERIOD]]
**Destruction method and owner:** [[DESTRUCTION_METHOD_OWNER]]
**Destruction certificate/reference:** [[CERTIFICATE_REFERENCE]]

### 5.8 Incident handling

Processing stops immediately for suspected PHI exposure, unauthorized access,
malware, cross-patient association, incorrect pseudonym mapping, model/artifact
tampering, unexplained count mismatch, or protocol breach. The operator must:

1. isolate the affected system without destroying evidence;
2. preserve relevant logs and hashes;
3. notify the PI, data custodian, DPO/privacy contact, and IT/security owner using
   the institution's required timeline;
4. record affected data, systems, users, and time period;
5. follow institutional incident and breach-assessment procedures;
6. resume only after written authorization and documented corrective action.

No project member may independently decide that a suspected breach is harmless
or outside notification requirements.

---

<!-- PAGE BREAK -->

## ส่วนที่ 6 Reference-standard and adjudication plan

### 6.1 Reader qualifications

| Role | Minimum proposed qualification | Institution-approved person |
|---|---|---|
| Reader 1 | Qualified radiologist or other specialist approved by clinical PI with relevant wrist-radiograph experience | [[NAME_TITLE_QUALIFICATIONS]] |
| Reader 2 | Independent qualified reader with relevant experience | [[NAME_TITLE_QUALIFICATIONS]] |
| Adjudicator | Senior qualified specialist, independent from model development | [[NAME_TITLE_QUALIFICATIONS]] |
| Reader coordinator | Trained person who manages blinded cases and audit records | [[NAME_TITLE]] |

The institution may approve a different arrangement with written justification.
Students and software agents may prepare files and tooling but cannot supply the
clinical reference standard without qualified supervision and approval.

### 6.2 Reader case-report fields

For each eligible study, capture:

- pseudonymous study key and reader/session identifier;
- evaluability and image-quality reason codes;
- fracture present/absent/indeterminate under the approved definition;
- lesion count and location annotations when localization is claimed;
- anatomy/site, laterality, fracture type and displacement if reliably defined;
- confidence using a predefined scale;
- presence of cast, implant, artifact, growth plate/mimic, or prior surgery;
- additional evidence consulted under the approved workflow;
- review time and technical issues;
- adjudication outcome, reason, evidence, and adjudicator;
- no free-text patient identifier.

### 6.3 Blinding and independence

Primary reference readings occur before readers see AI output. Readers are
blinded to each other's answers until adjudication. The protocol will state
whether the original clinical report, follow-up, CT, or surgery evidence is
available at each phase. Model developers will not adjudicate clinical labels.

### 6.4 Disagreement process

1. Preserve both original readings unchanged.
2. Identify disagreement by a deterministic rule.
3. Provide the adjudicator only the information specified in the protocol.
4. Record the final adjudicated label and reason without deleting original data.
5. Mark unresolved cases as indeterminate and analyze them according to the SAP.
6. Unblind AI output only after the reference-standard dataset is locked.

### 6.5 Reference-standard quality report

Report reader completion, missingness, disagreement rate, adjudication rate,
inter-reader agreement with uncertainty where appropriate, annotation quality
checks, protocol deviations, and the number/reasons for indeterminate cases.
Agreement does not prove correctness and must not replace clinical adjudication.

---

## ส่วนที่ 7 Safety, risk, and stop rules

### 7.1 Risk statement

Although the Gate 1 evaluation is retrospective and has no intended effect on
care, it carries confidentiality, re-identification, cybersecurity, data
integrity, automation-bias, scientific-validity, and reputational risks. Those
risks are mitigated through written authorization, minimization,
de-identification, access control, blinding, artifact locks, audit trails,
independent clinical review, and transparent reporting.

### 7.2 Mandatory stop conditions

Stop affected processing and notify accountable owners for:

- suspected patient or staff identification in metadata, pixels, overlays, file
  names, reports, logs, screenshots, or outputs;
- cross-patient or cross-study association;
- unauthorized user, device, transfer, copy, or environment;
- evidence that the model, threshold, configuration, preprocessing, analysis, or
  manifest differs from the locked record;
- overlap between institutional evaluation cases and any development set;
- loss of blinding or exposure of AI results during reference-standard formation;
- unexplained cohort count, checksum, or label changes;
- use of outputs in real clinical decision-making outside an approved protocol;
- serious protocol deviation, malicious file, security incident, or instruction
  from EC/IRB, PI, DPO, data controller, or IT/security to stop.

### 7.3 Restart rule

Restart requires documented containment, impact assessment, corrective action,
verification of affected artifacts/cases, and written authorization from the
roles required by the institution. A deadline is not a valid reason to restart.

### 7.4 Result communication

Before institutional approval of the final report, results are confidential
research findings and must not be advertised as clinical validation. Reports
must include uncertainty, cohort flow, failures, exclusions, protocol
deviations, subgroup limitations, and the locked version. Publication and data
sharing follow EC/IRB, DUA, institutional, and authorship requirements.

---

<!-- PAGE BREAK -->

## ส่วนที่ 8 Governance and responsibilities

### 8.1 Responsibility matrix

| Activity | Accountable | Responsible | Required review/consultation | Evidence |
|---|---|---|---|---|
| Intended use and clinical claim | Clinical PI | Clinical protocol lead | Department head, safety/quality | Signed protocol |
| EC/IRB submission | Clinical PI/institution | Study coordinator | EC/IRB office | Decision letter |
| PDPA and data-use basis | Institutional data controller | DPO/privacy/legal | PI, data custodian | Privacy/DUA record |
| Cohort extraction | Data custodian | Authorized PACS/records staff | DPO, PI | Extraction log/manifest |
| De-identification validation | Data custodian/DPO | Authorized technical operator | IT/security, PI | Validation report |
| Reference standard | Clinical PI | Qualified readers/adjudicator | Statistician | Locked reader dataset |
| Sample size and SAP | Statistician/methodologist | Analyst | Clinical PI | Signed SAP/code hash |
| Model/artifact lock | Release owner | ML/verification leads | Independent custodian | Lock manifest/checksums |
| Secure environment | IT/security owner | System administrator | DPO, data custodian | Approval/test evidence |
| Analysis execution | Statistical owner | Authorized analyst | Independent verifier | Reproducible analysis log |
| Incident decision | Institutional safety/privacy owners | Incident lead | PI, IT, data controller | Incident/CAPA record |
| Publication | Institution/PI | Writing group | EC/IRB/DUA/communications as required | Publication approval |

### 8.2 Separation of duties

- The model developer cannot be the sole person who verifies the artifact lock.
- The development team cannot create or alter the clinical reference standard.
- The analyst cannot silently exclude cases or change endpoints after unblinding.
- The institution retains control over re-identification keys and clinical data.
- Only authorized clinical/institutional roles approve clinical, ethics, privacy,
  security, and regulatory decisions.

### 8.3 Conflicts of interest

All investigators, readers, developers, statisticians, and decision-makers must
declare financial, academic, supervisory, authorship, and product-development
interests according to institutional policy. Conflicts and mitigation measures
will be included in the protocol and final report.

---

## ส่วนที่ 9 Proposed accelerated schedule

This schedule begins only when accountable owners are available. Activities may
run in parallel but approvals may not be bypassed.

| Target window | Deliverable | Exit evidence |
|---|---|---|
| Day 0-1 | Gate 0 result and candidate selection/rejection | Locked evaluation and decision record |
| Day 1-3 | Clinical PI/site contacts confirmed; scope workshop | Named owners and agreed intended-use draft |
| Day 1-5 | Protocol, data specification, reference plan, SAP draft | Controlled drafts circulated |
| Day 2-7 | Aggregate feasibility query and environment plan | Feasibility counts; data-flow diagram |
| Day 3-10 | EC/IRB, PDPA/DUA, DPO and IT/security submissions | Submission receipts and open-action log |
| Day 5-12 | Reader/adjudicator and statistician approval | Signed reference-standard plan and SAP |
| Day 7-14 | Model/config/analysis lock and independent verification | Hash manifest and reproduction evidence |
| Institution-dependent | Written cohort authorization and required decisions | Gate 1 evidence package complete |

The project may achieve technical readiness before institutional approval. It
must remain **Gate 1 pending** until every mandatory signed decision is present.

---

<!-- PAGE BREAK -->

## ส่วนที่ 10 Gate 1 approval checklist

### 10.1 Mandatory evidence

| Gate 1 criterion | Evidence reference | Owner | Status/date |
|---|---|---|---|
| Intended use frozen | [[REFERENCE]] | [[CLINICAL_PI]] | [[STATUS_DATE]] |
| Protocol frozen and approved | [[REFERENCE]] | [[CLINICAL_PI_EC_IF_REQUIRED]] | [[STATUS_DATE]] |
| Independent cohort authorized | [[REFERENCE]] | [[INSTITUTIONAL_AUTHORITY]] | [[STATUS_DATE]] |
| EC/IRB determination complete | [[REFERENCE]] | [[EC_IRB]] | [[STATUS_DATE]] |
| Consent/waiver determination complete | [[REFERENCE]] | [[EC_IRB]] | [[STATUS_DATE]] |
| PDPA/data-use basis documented | [[REFERENCE]] | [[DATA_CONTROLLER_DPO]] | [[STATUS_DATE]] |
| DUA/data-sharing terms executed if required | [[REFERENCE]] | [[AUTHORIZED_SIGNATORIES]] | [[STATUS_DATE]] |
| Processing environment approved | [[REFERENCE]] | [[IT_SECURITY_DPO]] | [[STATUS_DATE]] |
| Reference-standard plan approved | [[REFERENCE]] | [[CLINICAL_PI_READERS]] | [[STATUS_DATE]] |
| Sample-size and SAP approved | [[REFERENCE]] | [[STATISTICIAN_CLINICAL_PI]] | [[STATUS_DATE]] |
| Model and weights locked | [[SHA256_REFERENCE]] | [[RELEASE_OWNER_VERIFIER]] | [[STATUS_DATE]] |
| Preprocessing/config/threshold locked | [[REFERENCE]] | [[RELEASE_OWNER_VERIFIER]] | [[STATUS_DATE]] |
| Analysis code locked and tested | [[REFERENCE]] | [[STATISTICAL_OWNER_VERIFIER]] | [[STATUS_DATE]] |
| No development/evaluation overlap unresolved | [[AUDIT_REFERENCE]] | [[DATA_OWNER_VERIFIER]] | [[STATUS_DATE]] |
| Incident/stop contacts active | [[CONTACT_RECORD]] | [[PI_DPO_IT]] | [[STATUS_DATE]] |

### 10.2 Gate decision

- ☐ **PASS:** All mandatory evidence is complete, verified, and signed. The team
  may begin the authorized retrospective evaluation under the approved protocol.
- ☐ **CONDITIONAL / NOT PASSED:** Outstanding conditions are listed below. No
  patient-level processing beyond explicitly authorized preparation may begin.
- ☐ **REJECT / RETURN FOR REVISION:** The package or candidate is unsuitable.

**Outstanding conditions:**

1. [[CONDITION_OWNER_DUE_DATE]]
2. [[CONDITION_OWNER_DUE_DATE]]
3. [[CONDITION_OWNER_DUE_DATE]]

**Gate decision record:** [[CONTROLLED_RECORD_ID]]

---

## ส่วนที่ 11 Signature and endorsement pages

Signatures indicate only the decision stated next to each role. No person signs
for another role unless formally delegated by the institution.

### 11.1 Scientific and clinical endorsement

I confirm that I have reviewed and approve the intended use, target population,
clinical objectives, reference-standard process, safety limitations, and stop
rules for the authorized retrospective study described in the final controlled
protocol.

| Role | Name/title | Signature | Date |
|---|---|---|---|
| Clinical principal investigator | [[NAME_TITLE]] | ____________________ | [[DATE]] |
| Department head or delegated clinical authority | [[NAME_TITLE]] | ____________________ | [[DATE]] |

### 11.2 Statistical and methodological approval

I confirm that the sample-size justification, endpoints, confidence-interval
methods, clustering, missing-data policy, subgroup plan, and analysis lock are
specified before access to AI results on the independent cohort.

| Role | Name/title | Signature | Date |
|---|---|---|---|
| Statistician/methodologist | [[NAME_TITLE_QUALIFICATIONS]] | ____________________ | [[DATE]] |

### 11.3 Data, privacy, and security endorsement

Each signatory confirms only their area of accountability and any attached
conditions. Signature does not replace the institution's formal decision record.

| Role | Name/title | Decision/reference | Signature/date |
|---|---|---|---|
| Institutional/data controller authority | [[NAME_TITLE]] | [[REFERENCE]] | ____________________ [[DATE]] |
| DPO/privacy owner | [[NAME_TITLE]] | [[REFERENCE]] | ____________________ [[DATE]] |
| Data/PACS custodian | [[NAME_TITLE]] | [[REFERENCE]] | ____________________ [[DATE]] |
| IT/security owner | [[NAME_TITLE]] | [[REFERENCE]] | ____________________ [[DATE]] |

### 11.4 Ethics determination

The EC/IRB determination must be attached as the committee's official record.
This signature table is an index only and cannot substitute for that record.

| Committee | Protocol/reference | Decision and date | Evidence location |
|---|---|---|---|
| [[EC_IRB_NAME]] | [[PROTOCOL_NUMBER]] | [[DECISION_DATE]] | [[CONTROLLED_REFERENCE]] |

### 11.5 Artifact-lock verification

We confirm that the listed model, code, preprocessing, configuration, threshold,
analysis, and manifest hashes were recorded before the independent cohort was
opened to the development team.

| Role | Name/title | Signature | Date/time/time zone |
|---|---|---|---|
| MedAI release owner | [[NAME_TITLE]] | ____________________ | [[TIMESTAMP]] |
| Independent verifier/custodian | [[NAME_TITLE]] | ____________________ | [[TIMESTAMP]] |

---

<!-- PAGE BREAK -->

## ภาคผนวก A Submission inventory

| Document/evidence | Identifier/version | Mandatory before Gate 1 | Status/reference |
|---|---|---|---|
| Institutional cover letter | MEDAI-G1-SUB-001 | Yes | This package |
| Final protocol | MEDAI-WRIST-RETRO-001 | Yes | [[REFERENCE]] |
| Intended-use statement | [[ID]] | Yes | [[REFERENCE]] |
| EC/IRB decision | Institution-issued | Yes/as determined | [[REFERENCE]] |
| Consent/waiver decision | Institution-issued | Yes | [[REFERENCE]] |
| Data-use/DUA record | Institution-issued | Yes/as required | [[REFERENCE]] |
| PDPA/privacy assessment | Institution-issued | Yes | [[REFERENCE]] |
| Data specification/flow | [[ID]] | Yes | [[REFERENCE]] |
| De-identification validation plan | [[ID]] | Yes | [[REFERENCE]] |
| IT/security environment approval | Institution-issued | Yes | [[REFERENCE]] |
| Reference-standard plan | [[ID]] | Yes | [[REFERENCE]] |
| Reader qualifications/conflicts/training | [[ID]] | Yes | [[REFERENCE]] |
| Sample-size calculation | [[ID]] | Yes | [[REFERENCE]] |
| Statistical analysis plan | [[ID]] | Yes | [[REFERENCE]] |
| Gate 0 evidence bundle | Run-specific | Yes | [[REFERENCE]] |
| Artifact-lock manifest/checksums | Run-specific | Yes | [[REFERENCE]] |
| Overlap/leakage audit | Run/site-specific | Yes | [[REFERENCE]] |
| Incident and stop contact tree | [[ID]] | Yes | [[REFERENCE]] |
| Regulatory/QMS consultation record | [[ID]] | Planned; does not delay research if institution agrees | [[REFERENCE]] |

---

## ภาคผนวก B Required contact sheet

Do not place personal contact details in a public repository. Store the completed
contact sheet only in the institution-approved controlled location.

| Function | Name/title | Secure contact method | Alternate/escalation |
|---|---|---|---|
| Clinical PI | [[CONTROLLED_COPY_ONLY]] | [[CONTROLLED_COPY_ONLY]] | [[CONTROLLED_COPY_ONLY]] |
| Study coordinator | [[CONTROLLED_COPY_ONLY]] | [[CONTROLLED_COPY_ONLY]] | [[CONTROLLED_COPY_ONLY]] |
| EC/IRB office | [[CONTROLLED_COPY_ONLY]] | [[CONTROLLED_COPY_ONLY]] | [[CONTROLLED_COPY_ONLY]] |
| Data custodian | [[CONTROLLED_COPY_ONLY]] | [[CONTROLLED_COPY_ONLY]] | [[CONTROLLED_COPY_ONLY]] |
| DPO/privacy | [[CONTROLLED_COPY_ONLY]] | [[CONTROLLED_COPY_ONLY]] | [[CONTROLLED_COPY_ONLY]] |
| IT/security incident desk | [[CONTROLLED_COPY_ONLY]] | [[CONTROLLED_COPY_ONLY]] | [[CONTROLLED_COPY_ONLY]] |
| MedAI release owner | [[CONTROLLED_COPY_ONLY]] | [[CONTROLLED_COPY_ONLY]] | [[CONTROLLED_COPY_ONLY]] |

---

## ภาคผนวก C References and standards

The following references guide the draft. The institution must determine the
applicable law, policy, version, and required evidence.

1. Thailand, Personal Data Protection Act B.E. 2562 (2019), official government
   publication and current subordinate regulations:
   https://www.dol.go.th/pdpa/new-home/
2. Forum for Ethical Review Committees in Thailand (FERCIT), Thai ethical
   guidelines for research involving humans:
   https://www.fercit.org/file/Thai_Ethical_Guidelines_Full.pdf
3. World Medical Association, Declaration of Helsinki — Ethical Principles for
   Medical Research Involving Human Participants:
   https://www.wma.net/policies-post/wma-declaration-of-helsinki/
4. DICOM PS3.15, Attribute Confidentiality Profiles and Basic Application Level
   Confidentiality Profile:
   https://dicom.nema.org/medical/dicom/current/output/chtml/part15/sect_6.9.html
5. Thai FDA, Software as a Medical Device (SaMD) screening, risk classification,
   and registration information:
   https://medical.fda.moph.go.th/samd-head/category/samd-01
   https://medical.fda.moph.go.th/samd-head/category/samd-02
   https://medical.fda.moph.go.th/samd-head/category/samd-03
6. IMDRF, Software as a Medical Device: Clinical Evaluation, N41 Final:2017:
   https://www.imdrf.org/sites/default/files/docs/imdrf/final/technical/imdrf-tech-170921-samd-n41-clinical-evaluation_1.pdf
7. Mongan J, Moy L, Kahn CE Jr. Checklist for Artificial Intelligence in Medical
   Imaging (CLAIM): A Guide for Authors and Reviewers. Radiology: Artificial
   Intelligence. Updated CLAIM 2024. https://doi.org/10.1148/ryai.240300
8. Sounderajah V, et al. The STARD-AI reporting guideline for diagnostic accuracy
   studies using artificial intelligence. Nature Medicine. 2025.
   https://doi.org/10.1038/s41591-025-03953-8
9. Collins GS, et al. TRIPOD+AI statement. BMJ. 2024;385:e078378.
   https://www.bmj.com/content/385/bmj-2023-078378
10. Vasey B, et al. DECIDE-AI reporting guideline for early-stage clinical
    evaluation of decision support systems. Nature Medicine. 2022.
    https://www.nature.com/articles/s41591-022-01772-9
11. ISO 14971:2019, Medical devices — Application of risk management to medical
    devices: https://www.iso.org/standard/72704.html
12. IEC 62304:2006+A1:2015, Medical device software — Software life cycle
    processes: https://webstore.iec.ch/en/publication/22794
13. IEC 81001-5-1:2021, Health software and health IT systems safety,
    effectiveness and security — Security activities in the product life cycle:
    https://webstore.iec.ch/en/publication/63293

References do not constitute compliance, certification, ethics approval, or
regulatory clearance. Controlled institutional decisions and verified evidence
remain required.

---

## ภาคผนวก D Final pre-submission quality check

- ☐ Every `[[PLACEHOLDER]]` is completed or marked Pending/N/A with a reason.
- ☐ No patient identifier, medical-record number, credential, or secret appears.
- ☐ Current Gate 0 status is accurate and supported by evidence.
- ☐ Intended use is narrow, internally consistent, and signed by the clinical PI.
- ☐ Target population, anatomy, modality, views, setting, and exclusions match.
- ☐ Primary endpoint and sample-size assumptions are approved before data access.
- ☐ Reader independence, blinding, annotation, and adjudication are unambiguous.
- ☐ Model, threshold, preprocessing, configuration, and analysis are locked.
- ☐ EC/IRB and consent/waiver decisions are attached, not self-declared.
- ☐ PDPA, DUA, controller/processor, DPO, retention, and deletion are resolved.
- ☐ DICOM pixel/overlay/private-tag risks are addressed.
- ☐ IT/security environment, access, audit, incident, backup, and destruction pass.
- ☐ Stop rules and accountable contacts are active.
- ☐ Claims do not exceed retrospective research evidence.
- ☐ Required signatures are genuine, dated, and within delegated authority.

**End of controlled draft MEDAI-G1-SUB-001 v0.1**
