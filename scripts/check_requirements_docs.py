#!/usr/bin/env python3
"""
ROBO-28 Requirements Documentation Checker

Verifies that all required IDs (O1-O5, NT1-NT5, D1-D7, KPI1-KPI5)
are present in requirements.csv and traceability_matrix.md.

Also verifies that KPI targets in kpi_definitions_PROPOSED.md match
the plan exactly.

Exit codes:
    0 = all checks passed
    1 = missing requirements or incorrect KPI targets
    2 = file not found or parsing error
"""

import sys
import csv
from pathlib import Path

# Define required IDs
REQUIRED_IDS = {
    'objectives': ['O1', 'O2', 'O3', 'O4', 'O5'],
    'non_technical': ['NT1', 'NT2', 'NT3', 'NT4', 'NT5'],
    'deliverables': ['D1', 'D2', 'D3', 'D4', 'D5', 'D6', 'D7'],
    'kpis': ['KPI1', 'KPI2', 'KPI3', 'KPI4', 'KPI5'],
}

# Flatten to single list
ALL_REQUIRED = []
for category in REQUIRED_IDS.values():
    ALL_REQUIRED.extend(category)

# KPI targets from plan (Section 8, KPI Tracking Table)
PLAN_KPI_TARGETS = {
    'KPI1': '≥ 80',  # Calibration fit to observed flow
    'KPI2': '≥ 80',  # Conclusion stability across calibrations
    'KPI3': '≥ baseline + 3',  # Independent data agreement (pp = percentage points)
    'KPI4': '≥ baseline + 3',  # Safe-recovery success rate under injected faults
    'KPI5': '0',  # Safety-envelope violation count
}


def check_csv_file(csv_path):
    """Check if all required IDs are present in requirements.csv"""
    print(f"Checking {csv_path}...")
    
    if not csv_path.exists():
        print(f"❌ ERROR: File not found: {csv_path}")
        return False
    
    found_ids = set()
    try:
        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                req_id = row.get('ID', '').strip()
                if req_id:
                    found_ids.add(req_id)
    except Exception as e:
        print(f"❌ ERROR: Failed to parse {csv_path}: {e}")
        return False
    
    # Check for missing IDs
    missing = [rid for rid in ALL_REQUIRED if rid not in found_ids]
    
    if missing:
        print(f"❌ FAILED: Missing IDs in {csv_path}: {', '.join(missing)}")
        return False
    else:
        print(f"✅ PASSED: All required IDs found in {csv_path}")
        return True


def check_traceability_md(md_path):
    """Check if all required IDs are present in traceability_matrix.md"""
    print(f"Checking {md_path}...")
    
    if not md_path.exists():
        print(f"❌ ERROR: File not found: {md_path}")
        return False
    
    try:
        with open(md_path, 'r', encoding='utf-8') as f:
            content = f.read()
    except Exception as e:
        print(f"❌ ERROR: Failed to read {md_path}: {e}")
        return False
    
    # Check for each required ID in the markdown content
    missing = [rid for rid in ALL_REQUIRED if rid not in content]
    
    if missing:
        print(f"❌ FAILED: Missing IDs in {md_path}: {', '.join(missing)}")
        return False
    else:
        print(f"✅ PASSED: All required IDs found in {md_path}")
        return True


def check_kpi_targets(kpi_defs_path):
    """Check that KPI targets in kpi_definitions_PROPOSED.md match plan"""
    print(f"Checking KPI targets in {kpi_defs_path}...")
    
    if not kpi_defs_path.exists():
        print(f"❌ ERROR: File not found: {kpi_defs_path}")
        return False
    
    try:
        with open(kpi_defs_path, 'r', encoding='utf-8') as f:
            content = f.read()
    except Exception as e:
        print(f"❌ ERROR: Failed to read {kpi_defs_path}: {e}")
        return False
    
    all_passed = True
    
    for kpi_id, expected_target in PLAN_KPI_TARGETS.items():
        # Look for the target in various formats
        # Check for "FROM PLAN:" followed by the target
        if f"**FROM PLAN:** {expected_target}" in content:
            print(f"  ✅ {kpi_id}: Correct target '{expected_target}' found")
        else:
            print(f"  ❌ {kpi_id}: Expected target '{expected_target}' not found or incorrect")
            print(f"     REQUIRED: '**FROM PLAN:** {expected_target}'")
            all_passed = False
    
    if all_passed:
        print(f"✅ PASSED: All KPI targets match plan")
    else:
        print(f"❌ FAILED: Some KPI targets do not match plan")
    
    return all_passed


def main():
    """Main checker function"""
    print("=" * 60)
    print("ROBO-28 Requirements Documentation Checker")
    print("=" * 60)
    print(f"Required IDs to verify: {len(ALL_REQUIRED)}")
    print(f"  Objectives (O1-O5): {len(REQUIRED_IDS['objectives'])}")
    print(f"  Non-Technical (NT1-NT5): {len(REQUIRED_IDS['non_technical'])}")
    print(f"  Deliverables (D1-D7): {len(REQUIRED_IDS['deliverables'])}")
    print(f"  KPIs (KPI1-KPI5): {len(REQUIRED_IDS['kpis'])}")
    print()
    print("KPI Targets from Plan:")
    for kpi_id, target in PLAN_KPI_TARGETS.items():
        print(f"  {kpi_id}: {target}")
    print("=" * 60)
    print()
    
    # Determine paths
    script_dir = Path(__file__).parent
    project_root = script_dir.parent
    docs_dir = project_root / "docs" / "00_requirements"
    
    csv_path = docs_dir / "requirements.csv"
    md_path = docs_dir / "traceability_matrix.md"
    kpi_path = docs_dir / "kpi_definitions_PROPOSED.md"
    
    # Run checks
    csv_ok = check_csv_file(csv_path)
    print()
    md_ok = check_traceability_md(md_path)
    print()
    kpi_ok = check_kpi_targets(kpi_path)
    print()
    
    # Summary
    print("=" * 60)
    if csv_ok and md_ok and kpi_ok:
        print("✅ ALL CHECKS PASSED")
        print("=" * 60)
        return 0
    else:
        print("❌ SOME CHECKS FAILED")
        if not csv_ok:
            print("  - requirements.csv check failed")
        if not md_ok:
            print("  - traceability_matrix.md check failed")
        if not kpi_ok:
            print("  - KPI targets check failed")
        print("=" * 60)
        return 1


if __name__ == "__main__":
    sys.exit(main())
