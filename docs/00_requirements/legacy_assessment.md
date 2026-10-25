# Legacy Code Assessment — Capstone.zip

**Date:** 2026-10-25

**Status:** NOT EXTRACTED — READ-ONLY REFERENCE ONLY

---

## Overview

The file `Capstone.zip` exists in the workspace root (`d:\ROBO-28-v2\Capstone.zip`). It represents an earlier implementation of a traffic simulation or related project. Per project instructions, this archive is treated as **untrusted reference material only**.

---

## Assessment Status

### Extraction Status
- ❌ **NOT EXTRACTED to active source tree**
- ⚠️ May be extracted to `legacy/` folder for inspection only
- ❌ **MUST NOT** be extracted into `src/` or any active development directory

### Trust Level
- 🚫 **UNTRUSTED** — all contents require verification before use
- 🚫 **RESULTS NOT VALID** — any simulation results, calibration outcomes, or metrics in the archive are not valid for ROBO-28
- 🚫 **DATASETS NOT VALIDATED** — any datasets in the archive must be independently verified

---

## File Inventory

**Status:** NOT YET INSPECTED

To inspect Capstone.zip contents, it should be extracted to `legacy/`:

```powershell
# COMMAND NOT YET EXECUTED
Expand-Archive -Path "Capstone.zip" -DestinationPath "legacy/capstone_extract" -Force
```

**Once extracted, contents should be listed in this document.**

---

## Potential Reuse Assessment

### What Could Be Reused (After Verification)

1. **Code Structure Patterns**
   - ✅ May reference architectural patterns (e.g., how to organize SUMO/TraCI scripts)
   - ✅ May provide examples of SUMO network creation
   - ⚠️ **MUST BE REVIEWED** — do not copy blindly

2. **Configuration File Formats**
   - ✅ May show example SUMO configuration XML structures
   - ✅ May demonstrate parameter file organization
   - ⚠️ **VERIFY CORRECTNESS** — examples may contain errors

3. **Test Scaffolding Ideas**
   - ✅ May show smoke test or unit test approaches
   - ⚠️ **ADAPT, DO NOT COPY** — test logic must match ROBO-28 requirements

4. **Documentation Templates**
   - ✅ May provide report structure ideas
   - ⚠️ **CONTENT MUST BE ORIGINAL** — no plagiarism

### What Must NOT Be Reused

1. ❌ **Simulation Results**
   - Any metrics, plots, or analysis outputs are invalid
   - ROBO-28 must generate its own results from scratch

2. ❌ **Calibration Parameters**
   - Calibration sets in Capstone.zip may not be scientifically justified for ROBO-28
   - ROBO-28 must define its own calibration parameter ranges with documented justification

3. ❌ **Datasets (Without Verification)**
   - If Capstone.zip contains traffic data, it must be independently validated
   - Source, processing steps, and quality must be documented for ROBO-28

4. ❌ **Conclusions or Interpretations**
   - Any research findings or claims in Capstone.zip are not valid for ROBO-28
   - ROBO-28 must draw its own conclusions from its own experiments

5. ❌ **Code With Unknown Provenance**
   - If code origin is unclear (e.g., copied from unknown source without attribution), do not use
   - Risk of licensing violations or undocumented dependencies

---

## Inspection Process (When Needed)

If Capstone.zip inspection is required:

1. **Extract to Legacy Folder:**
   ```powershell
   Expand-Archive -Path "Capstone.zip" -DestinationPath "legacy/capstone_extract" -Force
   Get-ChildItem -Path "legacy/capstone_extract" -Recurse | Select-Object FullName, Length
   ```

2. **Inventory Contents:**
   - List all files and their purposes
   - Identify code files, data files, results files, documentation

3. **Assess Each Component:**
   - Code: Can structure/patterns be referenced? Are there licensing issues?
   - Data: Is provenance documented? Can it be validated?
   - Results: Mark as "REFERENCE ONLY — DO NOT TRUST"
   - Documentation: Can templates be adapted (with original content)?

4. **Document Assessment:**
   - Update this file with inventory and reuse decisions
   - For each component: REUSABLE (with verification) / REFERENCE ONLY / DO NOT USE

5. **Isolate from Active Code:**
   - Keep all Capstone material in `legacy/`
   - Never import Capstone code directly into `src/`
   - If adapting patterns, rewrite in ROBO-28 style with attribution

---

## Current Recommendations

### Before Extraction
- ✅ Complete Phase 0 requirements documentation (current phase)
- ✅ Establish ROBO-28 architecture and coding standards
- ✅ Get user approval on KPI definitions and rubrics

### If/When Extracted
- 🔍 Inspect for useful architectural patterns or SUMO examples
- 📝 Document what is found and what (if anything) could be referenced
- 🚫 Do not trust results, conclusions, or unverified datasets
- ⚠️ Treat as "prior art" reference, not validated code

### Default Stance
**When in doubt, DO NOT USE.** It is safer to implement from scratch than to risk importing unverified logic, incorrect calibrations, or fabricated results.

---

## Summary

| Category | Status | Recommendation |
|----------|--------|----------------|
| Extraction | NOT EXTRACTED | Extract only to `legacy/` if needed for reference |
| Code | NOT INSPECTED | May reference patterns; do not copy without review |
| Data | NOT VALIDATED | Independent verification required |
| Results | UNTRUSTED | Do not use; generate new results for ROBO-28 |
| Conclusions | INVALID | ROBO-28 must draw its own conclusions |

---

## Updates

| Date | Action | Notes |
|------|--------|-------|
| 2026-10-25 | Initial assessment | Capstone.zip exists; not yet extracted or inspected |

**Next Action:** No immediate action required. Extract and inspect only if specific reference is needed during implementation phases.
