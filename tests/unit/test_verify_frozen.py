"""Unit tests for scripts/verify_frozen.py"""
import pytest
import json
import tempfile
import os
import shutil
import subprocess
from pathlib import Path


class TestVerifyFrozen:
    """Test verify_frozen.py script behavior"""
    
    def test_verify_frozen_passes_with_unmodified_files(self):
        """verify_frozen.py exits 0 when frozen files are unmodified"""
        result = subprocess.run(
            ["python", "scripts/verify_frozen.py"],
            cwd="d:/ROBO-28-v2",
            capture_output=True,
            text=True
        )
        assert result.returncode == 0
        assert "VERIFICATION PASSED" in result.stdout
    
    def test_verify_frozen_fails_with_modified_file(self):
        """verify_frozen.py exits 1 when a frozen file is altered"""
        frozen_file = Path("d:/ROBO-28-v2/docs/00_requirements/kpi_definitions.md")
        backup_file = Path("d:/ROBO-28-v2/docs/00_requirements/kpi_definitions.md.backup")
        
        # Backup original
        shutil.copy(frozen_file, backup_file)
        
        try:
            # Modify the file
            with open(frozen_file, 'a') as f:
                f.write("\n# MODIFIED FOR TEST\n")
            
            # Run verify_frozen.py
            result = subprocess.run(
                ["python", "scripts/verify_frozen.py"],
                cwd="d:/ROBO-28-v2",
                capture_output=True,
                text=True
            )
            
            # Should fail
            assert result.returncode == 1
            assert "MISMATCH" in result.stdout or "VERIFICATION FAILED" in result.stdout
        
        finally:
            # Restore original
            shutil.move(backup_file, frozen_file)
    
    def test_verify_frozen_detects_missing_file(self):
        """verify_frozen.py fails when a frozen file is missing"""
        frozen_file = Path("d:/ROBO-28-v2/docs/00_requirements/rubrics.md")
        backup_file = Path("d:/ROBO-28-v2/docs/00_requirements/rubrics.md.backup")
        
        # Backup original
        shutil.move(frozen_file, backup_file)
        
        try:
            # Run verify_frozen.py
            result = subprocess.run(
                ["python", "scripts/verify_frozen.py"],
                cwd="d:/ROBO-28-v2",
                capture_output=True,
                text=True
            )
            
            # Should fail with exit code 2 (error, not mismatch)
            assert result.returncode == 2
            assert "not found" in result.stdout or "ERROR" in result.stdout
        
        finally:
            # Restore original
            shutil.move(backup_file, frozen_file)
