#!/usr/bin/env python3
"""
Verify that frozen KPI and rubric files haven't been modified.

Computes SHA-256 hashes of kpi_definitions.md and rubrics.md
and compares them against the frozen hashes in FROZEN_HASHES.json.

Exit codes:
    0 = hashes match (integrity verified)
    1 = hash mismatch (files have been modified)
    2 = missing files or JSON
"""

import sys
import json
import hashlib
from pathlib import Path


def compute_sha256(file_path):
    """Compute SHA-256 hash of a file"""
    sha256 = hashlib.sha256()
    with open(file_path, 'rb') as f:
        while chunk := f.read(8192):
            sha256.update(chunk)
    return sha256.hexdigest()


def main():
    """Verify frozen hashes"""
    print("=" * 60)
    print("ROBO-28 Frozen Definition Verifier")
    print("=" * 60)
    
    # Paths
    script_dir = Path(__file__).parent
    project_root = script_dir.parent
    docs_dir = project_root / "docs" / "00_requirements"
    
    frozen_hashes_path = docs_dir / "FROZEN_HASHES.json"
    kpi_defs_path = docs_dir / "kpi_definitions.md"
    rubrics_path = docs_dir / "rubrics.md"
    
    # Check files exist
    if not frozen_hashes_path.exists():
        print(f"❌ ERROR: {frozen_hashes_path} not found")
        return 2
    
    if not kpi_defs_path.exists():
        print(f"❌ ERROR: {kpi_defs_path} not found")
        return 2
    
    if not rubrics_path.exists():
        print(f"❌ ERROR: {rubrics_path} not found")
        return 2
    
    # Load frozen hashes
    try:
        with open(frozen_hashes_path, 'r', encoding='utf-8') as f:
            frozen_data = json.load(f)
    except Exception as e:
        print(f"❌ ERROR: Failed to load frozen hashes: {e}")
        return 2
    
    frozen_hashes = frozen_data.get('hashes', {})
    
    # Compute current hashes
    print("\nComputing current file hashes...")
    current_kpi_hash = compute_sha256(kpi_defs_path)
    current_rubrics_hash = compute_sha256(rubrics_path)
    
    print(f"  kpi_definitions.md:  {current_kpi_hash}")
    print(f"  rubrics.md:          {current_rubrics_hash}")
    
    # Get expected hashes
    expected_kpi_hash = frozen_hashes.get('kpi_definitions.md')
    expected_rubrics_hash = frozen_hashes.get('rubrics.md')
    
    if not expected_kpi_hash or not expected_rubrics_hash:
        print("\n❌ ERROR: Missing expected hashes in FROZEN_HASHES.json")
        return 2
    
    print("\nExpected frozen hashes:")
    print(f"  kpi_definitions.md:  {expected_kpi_hash}")
    print(f"  rubrics.md:          {expected_rubrics_hash}")
    
    # Verify
    print("\nVerifying integrity...")
    all_match = True
    
    if current_kpi_hash == expected_kpi_hash:
        print("  ✅ kpi_definitions.md: MATCH")
    else:
        print("  ❌ kpi_definitions.md: MISMATCH")
        all_match = False
    
    if current_rubrics_hash == expected_rubrics_hash:
        print("  ✅ rubrics.md: MATCH")
    else:
        print("  ❌ rubrics.md: MISMATCH")
        all_match = False
    
    print("\n" + "=" * 60)
    if all_match:
        print("✅ VERIFICATION PASSED: All frozen files intact")
        print("=" * 60)
        return 0
    else:
        print("❌ VERIFICATION FAILED: Frozen files have been modified")
        print("\nFrozen definitions must not be changed after freezing.")
        print("If changes are necessary, create a new versioned file")
        print("and document the justification.")
        print("=" * 60)
        return 1


if __name__ == "__main__":
    sys.exit(main())
