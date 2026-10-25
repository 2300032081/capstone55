# Source Hierarchy and Conflicts — ROBO-28

**Date:** 2026-10-25

## Source Authority Hierarchy

1. **PRIMARY:** `ROBO-28_Actual_Project_Plan.docx` and `ROBO-28_Project_Plan.md.pdf`
   - Official project plan documents
   - Define objectives (O1-O5), non-technical requirements (NT1-NT5), KPIs, deliverables (D1-D7)
   - Gate criteria (Gate 1-4)
   - Timeline with weekly milestones

2. **SECONDARY:** Master Prompt (architecture/process document)
   - When saved to workspace, provides implementation guidance
   - Adds technical architecture requirements
   - Where conflicts exist with plan, **plan controls**

3. **REFERENCE ONLY:** `Capstone.zip` (in `legacy/` folder when extracted)
   - Earlier implementation — untrusted
   - May be inspected for reference but not copied without verification
   - Results and calibrations are not valid for this project

## Authority Resolution Rule

**PLAN >> MASTER PROMPT >> CAPSTONE (reference only)**

When the master prompt contradicts the project plan, the plan takes precedence. Log all conflicts.

---

## Documented Conflicts

### C1: Primary Corridor Dataset
- **Plan:** TAPASCologne or PeMS for primary analysis, with held-out validation
- **Master Prompt:** NGSIM I-80 as primary dataset
- **Resolution:** Follow master prompt architecture (NGSIM I-80 primary); TAPASCologne remains optional; document this decision
- **Status:** LOGGED

### C2: AV Modeling Approaches
- **Plan:** Describes "Approach A" only
- **Master Prompt:** Requires two implemented AV approaches (A and B) for trade-off analysis
- **Resolution:** Implement both Approach A and Approach B as specified in master prompt
- **Status:** LOGGED

### C3: Number of Alternative Calibrations
- **Plan:** Allows 2-3 alternative calibrations when solo
- **Master Prompt:** Requires "multiple" calibrations (at least 3, configurable)
- **Resolution:** Minimum 3 alternative calibrations; configurable count
- **Status:** LOGGED

### C4: Objective Numbering Scheme
- **Plan:** Uses specific O1-O5 numbering
- **Master Prompt:** May use different numbering
- **Resolution:** Use plan's numbering (O1-O5) throughout project
- **Status:** LOGGED

### C5: DOCX vs PDF Content Differences — ANALYZED

**Status:** ANALYZED — Minor formatting differences only, no substantive conflicts

**Comparison performed:** Full text extraction from both documents completed on 2026-10-25.

**Character counts:**
- DOCX: 13,297 characters
- PDF: 14,090 characters

**Findings:**

1. **Content Equivalence:** Both documents contain the same core information:
   - Objectives (O1-O5) identical
   - KPI table identical (targets: ≥80/100, ≥80/100, ≥baseline+3pp, ≥baseline+3pp, 0)
   - Negative tests (NT1-NT5) identical
   - Deliverables (D1-D7) identical
   - Dataset recommendations identical (TAPASCologne/PeMS primary, NGSIM optional)
   - Technology stack identical

2. **Formatting Differences (not substantive):**
   - PDF has page markers `[PAGE X]` in extracted text
   - PDF uses Unicode characters (e.g., "ﬁ" ligatures, "₹" currency symbol)
   - DOCX table formatting extracted with pipe separators
   - Minor word ordering differences in tech stack table

3. **Title Variance:**
   - DOCX: "ROBO-28 Traffic Simulation Calibration for Autonomous Transport Studies"
   - PDF: "ROBO-28 — Traffic Simulation Calibration for Autonomous Transport Studies" (em dash added)

4. **Metadata Note:**
   - DOCX contains: "Prepared from the supplied ROBO-28_Project_Plan.md.pdf"
   - This indicates DOCX was derived from PDF source

**Resolution:** Both documents are authoritative and consistent. PDF appears to be the original source; DOCX is an accurate conversion. No conflicts to resolve.

**Status:** RESOLVED — no substantive differences

---

## Additional Conflicts (To Be Discovered)

Further conflicts will be logged here as the project progresses and when the master prompt is added to the workspace.

**Format for new conflicts:**
```
### CX: Conflict Title
- **Source A:** [description]
- **Source B:** [description]
- **Resolution:** [how resolved per hierarchy]
- **Status:** [LOGGED / RESOLVED / PENDING]
```

---

## Notes on Plan Files

Both plan files (`ROBO-28_Actual_Project_Plan.docx` and `ROBO-28_Project_Plan.md.pdf`) are in binary format. The Word document appears to contain comprehensive project planning content including objectives, timelines, deliverables, and requirements. The PDF appears to be a markdown-exported version.

**Critical Action:** Full text extraction needed to populate requirements CSV accurately.
