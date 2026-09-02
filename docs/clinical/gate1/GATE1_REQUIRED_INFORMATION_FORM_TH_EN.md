# แบบรวบรวมข้อมูลเพื่อจัดทำคำขอ Gate 1 / Gate 1 Required Information Form

**โครงการ / Project:** MedAI controlled clinical evaluation programme
**เอกสาร / Document:** G1-FRM-001
**รุ่น / Version:** 0.1
**สถานะ / Status:** Controlled draft — completion does not constitute approval
**วันที่ / Date:** 2 September 2026

> คำแนะนำ: กรุณากรอกทุกช่องด้วยข้อมูลที่ตรวจสอบได้ หากยังไม่มีให้ระบุ
> “Pending” พร้อมชื่อผู้รับผิดชอบและวันที่คาดว่าจะได้รับคำตอบ ห้ามใส่ข้อมูลผู้ป่วย
> เลข HN เลขบัตรประชาชน credentials หรือความลับของสถาบันในเอกสารฉบับนี้
>
> Instruction: Complete every field with verified information. If unavailable,
> enter “Pending”, the accountable owner, and the expected decision date. Do not
> enter patient identifiers, medical-record numbers, credentials, or institutional
> secrets in this form.

## A. ข้อมูลหน่วยงานและผู้รับผิดชอบ / Institution and accountable owners

| Field | Verified response |
|---|---|
| ชื่อสถาบัน / Institution | [[INSTITUTION_NAME]] |
| โรงพยาบาล/วิทยาเขต / Hospital or campus | [[HOSPITAL_OR_CAMPUS]] |
| ภาควิชา/หน่วยงาน / Department or unit | [[DEPARTMENT]] |
| ผู้มีอำนาจอนุญาตในนามสถาบัน / Institutional authorizing official | [[AUTHORIZING_OFFICIAL_NAME_TITLE]] |
| หัวหน้าโครงการวิจัยทางคลินิก / Clinical principal investigator | [[CLINICAL_PI_NAME_TITLE_QUALIFICATIONS]] |
| ผู้ประสานงานโครงการ / Project coordinator | [[PROJECT_COORDINATOR_CONTACT]] |
| เจ้าของข้อมูลหรือผู้แทน / Data controller representative | [[DATA_CONTROLLER_REPRESENTATIVE]] |
| ผู้ดูแล PACS/เวชระเบียน / PACS or records custodian | [[DATA_CUSTODIAN]] |
| DPO/เจ้าหน้าที่ความเป็นส่วนตัว / DPO or privacy contact | [[DPO_PRIVACY_CONTACT]] |
| IT/ความมั่นคงปลอดภัย / IT and security owner | [[IT_SECURITY_CONTACT]] |
| นักสถิติ/นักระเบียบวิธี / Statistician or methodologist | [[STATISTICIAN_NAME_QUALIFICATIONS]] |
| เจ้าของผลิตภัณฑ์/ผู้รับผิดชอบ release / Product and release owner | [[MEDAI_RELEASE_OWNER]] |

## B. การยืนยันขอบเขตการใช้งาน / Intended-use confirmation

กรุณาเลือกเพียงหนึ่ง primary workflow สำหรับ Gate 1 และขีดฆ่าตัวเลือกที่ไม่ใช้
หรือระบุว่าเป็น exploratory endpoint เท่านั้น

- ☐ **แนะนำสำหรับ Gate 1:** offline clinician-only second reader; ผล AI ไม่ถูก
  แสดงในเวชระเบียนและไม่เปลี่ยนลำดับคิว การวินิจฉัย หรือการรักษา
- ☐ Simulated worklist prioritization; ประเมินย้อนหลังเท่านั้นและไม่เปลี่ยนคิวจริง
- ☐ อื่น ๆ / Other: [[OTHER_PROPOSED_WORKFLOW]]

| Scope decision | Verified response |
|---|---|
| Target condition | [[TARGET_CONDITION_PRECISE_DEFINITION]] |
| Anatomy | [[ANATOMY_SCOPE]] |
| Modality | [[MODALITY]] |
| Accepted projections/views | [[ACCEPTED_VIEWS]] |
| Target age range | [[AGE_RANGE]] |
| Clinical setting | [[CLINICAL_SETTING]] |
| Intended users | [[INTENDED_USERS]] |
| Primary unit of analysis | [[PATIENT_STUDY_IMAGE_OR_LESION]] |
| Output shown to users | [[OUTPUT_SCOPE]] |
| Explicit non-intended uses | [[NON_INTENDED_USES]] |
| Required abstention/rejection conditions | [[ABSTENTION_CONDITIONS]] |
| Required primary endpoint and minimum criterion | [[PRIMARY_ENDPOINT_AND_CRITERION]] |

## C. Independent retrospective cohort

| Cohort question | Verified response |
|---|---|
| Proposed date range | [[COHORT_DATE_RANGE]] |
| Estimated eligible studies | [[ESTIMATED_ELIGIBLE_STUDIES]] |
| Estimated fracture-positive studies | [[ESTIMATED_POSITIVES]] |
| Estimated fracture-negative studies | [[ESTIMATED_NEGATIVES]] |
| Consecutive or randomly sampled | [[SAMPLING_METHOD]] |
| Prior overlap with MedAI training/validation/testing | [[OVERLAP_CHECK_RESULT_OR_PLAN]] |
| Available DICOM objects and transfer syntaxes | [[DICOM_AVAILABILITY]] |
| Available reports/follow-up/CT/surgery evidence | [[REFERENCE_EVIDENCE_AVAILABILITY]] |
| Paediatric participants included | [[YES_NO_AND_AGE_RANGE]] |
| Multi-study or bilateral examinations | [[HANDLING_PLAN]] |
| Existing research registry or data warehouse | [[SOURCE_SYSTEM]] |
| Data extraction owner | [[EXTRACTION_OWNER]] |
| Feasibility count date and evidence | [[FEASIBILITY_COUNT_EVIDENCE]] |

## D. Reference-standard team and workflow

| Requirement | Verified response |
|---|---|
| Reader 1: name, role, specialty, experience | [[READER_1]] |
| Reader 2: name, role, specialty, experience | [[READER_2]] |
| Adjudicator: name, role, specialty, experience | [[ADJUDICATOR]] |
| Readers independent from model development | [[YES_NO_EXPLANATION]] |
| Readers blinded to AI output during primary reference reading | [[YES_NO]] |
| Readers blinded to each other before adjudication | [[YES_NO]] |
| Clinical information available to readers | [[READER_INFORMATION_SET]] |
| Definition of a positive study | [[POSITIVE_DEFINITION]] |
| Localization annotation format | [[BOX_POINT_SEGMENT_OR_NOT_REQUIRED]] |
| Disagreement/adjudication rule | [[ADJUDICATION_RULE]] |
| Incidental finding handling | [[INCIDENTAL_FINDING_POLICY]] |
| Reader training/calibration session | [[DATE_OWNER_AND_MATERIAL]] |

## E. Ethics, legal, and privacy determinations

Only the responsible institution and EC/IRB may make these determinations.

| Determination | Verified response / evidence reference |
|---|---|
| EC/IRB responsible committee | [[EC_IRB_NAME]] |
| Submission route | [[EXEMPT_EXPEDITED_FULL_OR_PENDING]] |
| Protocol number | [[PROTOCOL_NUMBER_OR_PENDING]] |
| Consent/waiver determination | [[CONSENT_WAIVER_DECISION_OR_PENDING]] |
| PDPA lawful basis determined by institution | [[LAWFUL_BASIS_AND_APPROVER]] |
| Sensitive health-data basis/condition | [[SENSITIVE_DATA_CONDITION]] |
| Data controller(s) | [[DATA_CONTROLLERS]] |
| Data processor(s), if any | [[DATA_PROCESSORS]] |
| DUA/data-sharing agreement required | [[YES_NO_AND_OWNER]] |
| Cross-institution transfer permitted | [[YES_NO_CONDITIONS]] |
| DPIA/privacy assessment required | [[YES_NO_STATUS]] |
| Data-subject communication required | [[YES_NO_DECISION]] |
| Secondary use/publication conditions | [[CONDITIONS]] |
| Regulatory/SaMD consultation owner | [[REGULATORY_OWNER]] |

## F. Processing environment and security

| Control | Verified response |
|---|---|
| Approved processing location | [[ON_PREMISES_OR_APPROVED_ENVIRONMENT]] |
| Physical host owner and location | [[HOST_OWNER_LOCATION]] |
| Internet/network restrictions | [[NETWORK_CONTROLS]] |
| Encryption at rest | [[ENCRYPTION_AT_REST]] |
| Encryption in transit | [[ENCRYPTION_IN_TRANSIT]] |
| Named authorized users | [[AUTHORIZED_USER_LIST_REFERENCE]] |
| Authentication and least privilege | [[ACCESS_CONTROL]] |
| Audit-log owner and retention | [[AUDIT_LOG_CONTROL]] |
| Re-identification key owner and separation | [[KEY_CUSTODIAN]] |
| Backup and restore | [[BACKUP_RESTORE]] |
| Incident contact and response window | [[INCIDENT_CONTACT_SLA]] |
| Approved data-retention period | [[RETENTION_PERIOD]] |
| Verified deletion/destruction method | [[DELETION_METHOD]] |
| DICOM de-identification tool and version | [[DEIDENTIFIER_VERSION]] |
| Pixel/overlay/burned-in text inspection | [[PIXEL_INSPECTION_METHOD]] |
| De-identification validation owner | [[DEID_VALIDATION_OWNER]] |

## G. Model and analysis lock information

Complete only after Gate 0 has passed. Hashes must be generated from the exact
artifacts provided for independent evaluation.

| Locked item | Verified value |
|---|---|
| Model identifier/version | [[LOCKED_MODEL_ID]] |
| Model SHA-256 | [[MODEL_SHA256]] |
| Source commit | [[GIT_COMMIT]] |
| Container/environment or dependency lock | [[ENVIRONMENT_LOCK]] |
| Preprocessing configuration and SHA-256 | [[PREPROCESSING_LOCK]] |
| Decision threshold(s) | [[LOCKED_THRESHOLDS]] |
| Analysis code/version and SHA-256 | [[ANALYSIS_LOCK]] |
| Dataset split/manifest checksum | [[MANIFEST_SHA256]] |
| Independent lock custodian | [[LOCK_CUSTODIAN]] |
| Lock date/time/time zone | [[LOCK_TIMESTAMP]] |

## H. Approval tracker

| Approval/evidence | Owner | Status | Target date | Document/reference |
|---|---|---|---|---|
| Clinical PI accepts scope and safety rules | [[OWNER]] | [[STATUS]] | [[DATE]] | [[REFERENCE]] |
| Department/site feasibility | [[OWNER]] | [[STATUS]] | [[DATE]] | [[REFERENCE]] |
| EC/IRB determination | [[OWNER]] | [[STATUS]] | [[DATE]] | [[REFERENCE]] |
| Institutional/data-use authorization | [[OWNER]] | [[STATUS]] | [[DATE]] | [[REFERENCE]] |
| PDPA/privacy/DPO review | [[OWNER]] | [[STATUS]] | [[DATE]] | [[REFERENCE]] |
| Data custodian extraction approval | [[OWNER]] | [[STATUS]] | [[DATE]] | [[REFERENCE]] |
| IT/security environment approval | [[OWNER]] | [[STATUS]] | [[DATE]] | [[REFERENCE]] |
| Reference-standard plan approval | [[OWNER]] | [[STATUS]] | [[DATE]] | [[REFERENCE]] |
| Statistical-analysis plan approval | [[OWNER]] | [[STATUS]] | [[DATE]] | [[REFERENCE]] |
| Model/config/analysis lock verified | [[OWNER]] | [[STATUS]] | [[DATE]] | [[REFERENCE]] |

## I. ผู้จัดทำและการตรวจสอบแบบฟอร์ม / Form completion record

| Role | Name and title | Signature | Date |
|---|---|---|---|
| Prepared by | [[NAME_TITLE]] | ____________________ | [[DATE]] |
| Verified by project coordinator | [[NAME_TITLE]] | ____________________ | [[DATE]] |
| Reviewed by clinical PI | [[NAME_TITLE]] | ____________________ | [[DATE]] |

การลงนามในส่วนนี้ยืนยันความถูกต้องของข้อมูลที่กรอกเท่านั้น ไม่ใช่การอนุมัติ
โครงการวิจัย การใช้ข้อมูล หรือการใช้งานทางคลินิก เว้นแต่สถาบันจะระบุเป็นหนังสือ
ต่างหาก

Signatures in this section confirm the accuracy of the supplied administrative
information only. They do not constitute research, data-use, or clinical-use
approval unless the institution expressly states otherwise in a separate
authorized record.
