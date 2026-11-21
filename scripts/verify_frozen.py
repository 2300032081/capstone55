#!/usr/bin/env python3
"""
Verify Frozen Definition Integrity

Checks that frozen KPI, rubric, held-out split, and baseline files have not been modified
by comparing current SHA-256 hashes against stored expected hashes.

Exit codes:
  0: All frozen files match expected hashes
  1: One or more files have been modified (hash mismatch)
  2: Error (missing file, missing hash, etc.)
"""

import sys
import hashlib
import json
from pathlib import Path


def compute_sha256(file_path: Path) -> str:
    """
    Compute SHA-256 hash of a file.
    
    Args:
        file_path: Path to file
    
    Returns:
        Hex digest of SHA-256 hash
    """
    sha256 = hashlib.sha256()
    with open(file_path, 'rb') as f:
        while True:
            chunk = f.read(8192)
            if not chunk:
                break
            sha256.update(chunk)
    return sha256.hexdigest()


def main():
    """Main verification function"""
    print("=" * 60)
    print("ROBO-28 Frozen Definition Verifier")
    print("=" * 60)
    
    # Paths
    repo_root = Path(__file__).parent.parent
    docs_dir = repo_root / "docs" / "00_requirements"
    frozen_hashes_path = docs_dir / "FROZEN_HASHES.json"
    required_files = (
        "kpi_definitions.md",
        "rubrics.md",
        "split_definition.md",
        "baseline_variability.json",
    )

    for path in (frozen_hashes_path, *(docs_dir / name for name in required_files)):
        if not path.is_file():
            print(f"\n[ERROR] {path} not found")
            print("=" * 60)
            return 2

    # Load frozen hashes
    try:
        with open(frozen_hashes_path, 'r', encoding='utf-8') as f:
            frozen_data = json.load(f)
    except Exception as e:
        print(f"\n[ERROR] Failed to load frozen hashes: {e}")
        print("=" * 60)
        return 2
    
    frozen_hashes = frozen_data.get('hashes', {})
    
    if any(not frozen_hashes.get(name) for name in required_files):
        print("\n[ERROR] Missing expected hashes in FROZEN_HASHES.json")
        print("=" * 60)
        return 2

    print("\nVerifying integrity...")
    all_match = True
    for name, expected_hash in frozen_hashes.items():
        path = docs_dir / name
        if not path.is_file():
            print(f"  [ERROR] {path} not found")
            return 2
        current_hash = compute_sha256(path)
        if current_hash == expected_hash:
            print(f"  [PASS] {name}: MATCH")
        else:
            print(f"  [FAIL] {name}: MISMATCH")
            print(f"    Expected: {expected_hash}")
            print(f"    Actual:   {current_hash}")
            all_match = False

    print("\n" + "=" * 60)
    if all_match:
        print("[PASS] VERIFICATION PASSED: All frozen files intact")
        print("=" * 60)
        return 0
    else:
        print("[FAIL] VERIFICATION FAILED: Frozen files have been modified")
        print("\nFrozen definitions must not be changed after freezing.")
        print("If changes are necessary, create a new versioned file")
        print("and document the justification.")
        print("=" * 60)
        return 1


if __name__ == "__main__":
    sys.exit(main())
