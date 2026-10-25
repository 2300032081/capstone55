#!/usr/bin/env python3
"""
Environment Verification Script

Checks Python version, SUMO installation, and Python package availability.
Writes results/env_report.json with all detected versions.
Prints PASS/FAIL/MISSING/BLOCKED table.

Exit codes:
  0: All checks passed
  1: Some checks failed or missing
  2: Critical failure (Python version, SUMO missing)
"""

import sys
import json
import subprocess
from pathlib import Path
from dataclasses import dataclass, asdict
from typing import Dict, Optional


@dataclass
class EnvironmentCheck:
    """Result of an environment check"""
    name: str
    status: str  # PASS, FAIL, MISSING, BLOCKED, NOT_CHECKED
    version: Optional[str] = None
    message: Optional[str] = None


class EnvironmentVerifier:
    """Verify development environment for ROBO-28"""
    
    def __init__(self):
        self.results: Dict[str, EnvironmentCheck] = {}
        self.repo_root = Path(__file__).parent.parent
    
    def check_python_version(self) -> EnvironmentCheck:
        """Check Python version >= 3.11"""
        version = sys.version_info
        version_str = f"{version.major}.{version.minor}.{version.micro}"
        
        if version.major >= 3 and version.minor >= 11:
            return EnvironmentCheck(
                name="Python",
                status="PASS",
                version=version_str,
                message=f"Python {version_str} meets requirement (>=3.11)"
            )
        else:
            return EnvironmentCheck(
                name="Python",
                status="FAIL",
                version=version_str,
                message=f"Python {version_str} does not meet requirement (>=3.11)"
            )
    
    def check_sumo_tool(self, tool_name: str) -> EnvironmentCheck:
        """Check SUMO tool availability and version"""
        try:
            result = subprocess.run(
                [tool_name, "--version"],
                capture_output=True,
                text=True,
                timeout=5
            )
            
            if result.returncode == 0:
                # Parse version from output
                first_line = result.stdout.strip().split('\n')[0]
                parts = first_line.split()
                version = parts[-1] if parts else "unknown"
                
                return EnvironmentCheck(
                    name=tool_name,
                    status="PASS",
                    version=version,
                    message=f"{tool_name} {version} available"
                )
            else:
                return EnvironmentCheck(
                    name=tool_name,
                    status="FAIL",
                    version=None,
                    message=f"{tool_name} returned error code {result.returncode}"
                )
        
        except FileNotFoundError:
            return EnvironmentCheck(
                name=tool_name,
                status="MISSING",
                version=None,
                message=f"{tool_name} not found on PATH"
            )
        except subprocess.TimeoutExpired:
            return EnvironmentCheck(
                name=tool_name,
                status="FAIL",
                version=None,
                message=f"{tool_name} timed out"
            )
        except Exception as e:
            return EnvironmentCheck(
                name=tool_name,
                status="FAIL",
                version=None,
                message=f"{tool_name} error: {str(e)}"
            )
    
    def check_python_import(self, module_name: str, package_name: str = None) -> EnvironmentCheck:
        """Check if a Python package can be imported"""
        if package_name is None:
            package_name = module_name
        
        try:
            module = __import__(module_name)
            
            # Try to get version from package metadata first
            version = None
            try:
                import importlib.metadata
                version = importlib.metadata.version(package_name)
            except (importlib.metadata.PackageNotFoundError, Exception):
                pass
            
            # Fall back to __version__ attribute
            if not version or version == '0.0.0':
                version = getattr(module, '__version__', None)
            
            # If still no version, mark as UNKNOWN
            if not version or version == '0.0.0':
                version = 'UNKNOWN'
                status = 'WARN'
                message = f"{package_name} importable but version UNKNOWN"
            else:
                status = 'PASS'
                message = f"{package_name} {version} importable"
            
            return EnvironmentCheck(
                name=package_name,
                status=status,
                version=version,
                message=message
            )
        except ImportError as e:
            return EnvironmentCheck(
                name=package_name,
                status="MISSING",
                version=None,
                message=f"{package_name} not importable: {str(e)}"
            )
        except Exception as e:
            return EnvironmentCheck(
                name=package_name,
                status="FAIL",
                version=None,
                message=f"{package_name} error: {str(e)}"
            )
    
    def run_all_checks(self):
        """Run all environment checks"""
        print("=" * 70)
        print("ROBO-28 Environment Verification")
        print("=" * 70)
        print()
        
        # Python version check
        print("Checking Python version...")
        self.results['python'] = self.check_python_version()
        
        # SUMO tools
        print("Checking SUMO tools...")
        for tool in ['sumo', 'sumo-gui', 'netconvert', 'netgenerate']:
            self.results[tool] = self.check_sumo_tool(tool)
        
        # Python libraries from SUMO
        print("Checking SUMO Python libraries...")
        self.results['traci'] = self.check_python_import('traci')
        self.results['sumolib'] = self.check_python_import('sumolib')
        
        # Core Python packages
        print("Checking Python packages...")
        packages = [
            'pandas',
            'numpy',
            'scipy',
            'matplotlib',
            'seaborn',
            'optuna',
            'pytest',
            ('yaml', 'pyyaml'),  # yaml module, pyyaml package
            'pydantic'
        ]
        
        for item in packages:
            if isinstance(item, tuple):
                module_name, package_name = item
                self.results[package_name] = self.check_python_import(module_name, package_name)
            else:
                self.results[item] = self.check_python_import(item)
    
    def print_results_table(self):
        """Print results in a formatted table"""
        print()
        print("=" * 70)
        print("ENVIRONMENT CHECK RESULTS")
        print("=" * 70)
        print()
        print(f"{'Component':<20} {'Status':<10} {'Version':<15} {'Message'}")
        print("-" * 70)
        
        for name, result in self.results.items():
            status_display = result.status
            version_display = result.version or "-"
            message_display = result.message or ""
            
            # Truncate message if too long
            if len(message_display) > 30:
                message_display = message_display[:27] + "..."
            
            print(f"{name:<20} {status_display:<10} {version_display:<15} {message_display}")
        
        print()
    
    def print_summary(self):
        """Print summary counts"""
        status_counts = {}
        for result in self.results.values():
            status_counts[result.status] = status_counts.get(result.status, 0) + 1
        
        print("=" * 70)
        print("SUMMARY")
        print("=" * 70)
        
        for status in ['PASS', 'WARN', 'FAIL', 'MISSING', 'BLOCKED', 'NOT_CHECKED']:
            count = status_counts.get(status, 0)
            if count > 0:
                print(f"  {status}: {count}")
        
        print()
        
        # Overall status
        if status_counts.get('FAIL', 0) > 0 or status_counts.get('MISSING', 0) > 0:
            if self.results['python'].status != 'PASS':
                print("[BLOCKED] Python version requirement not met")
                return 2
            elif any(self.results[tool].status in ['FAIL', 'MISSING'] 
                    for tool in ['sumo', 'traci']):
                print("[BLOCKED] SUMO installation not complete")
                print()
                print("Install SUMO from: https://sumo.dlr.de/docs/Downloads.php")
                print("Set SUMO_HOME environment variable after installation")
                return 2
            else:
                print("[PARTIAL] Some components missing or failed")
                return 1
        elif status_counts.get('WARN', 0) > 0:
            print("[PASS] All environment checks passed (with warnings)")
            return 0
        else:
            print("[PASS] All environment checks passed")
            return 0
    
    def save_report(self):
        """Save environment report to JSON"""
        output_dir = self.repo_root / "results"
        output_dir.mkdir(exist_ok=True)
        
        output_file = output_dir / "env_report.json"
        
        report = {
            "python": {
                "version": sys.version,
                "version_info": {
                    "major": sys.version_info.major,
                    "minor": sys.version_info.minor,
                    "micro": sys.version_info.micro
                }
            },
            "checks": {name: asdict(result) for name, result in self.results.items()}
        }
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2)
        
        print(f"Environment report saved to: {output_file}")
        print()


def main():
    """Main verification function"""
    verifier = EnvironmentVerifier()
    verifier.run_all_checks()
    verifier.print_results_table()
    exit_code = verifier.print_summary()
    verifier.save_report()
    
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
