"""
SUMO Environment Detection and Version Checking

Locates SUMO installation, verifies required tools, and returns version information.
"""

import os
import sys
import subprocess
from pathlib import Path
from typing import Dict, Optional
from dataclasses import dataclass

from src.common.errors import SumoNotFoundError


@dataclass
class SumoEnvironment:
    """SUMO installation environment information"""
    sumo_home: Path
    sumo_version: str
    sumo_gui_version: str
    netconvert_version: str
    netgenerate_version: str
    traci_version: str
    sumolib_version: str
    tools_on_path: bool


def locate_sumo_home() -> Optional[Path]:
    """
    Locate SUMO installation directory.
    
    Checks in order:
    1. SUMO_HOME environment variable
    2. Default installation paths
    
    Returns:
        Path to SUMO installation or None if not found
    """
    # Check SUMO_HOME environment variable
    sumo_home = os.environ.get('SUMO_HOME')
    if sumo_home:
        sumo_path = Path(sumo_home)
        if sumo_path.exists():
            return sumo_path
    
    # Check default Windows installation paths
    default_paths = [
        Path("C:/Program Files (x86)/Eclipse/Sumo"),
        Path("C:/Program Files/Eclipse/Sumo"),
        Path("C:/SUMO"),
    ]
    
    for path in default_paths:
        if path.exists():
            return path
    
    return None


def get_tool_version(tool_name: str) -> Optional[str]:
    """
    Get version of a SUMO tool.
    
    Args:
        tool_name: Name of tool (sumo, sumo-gui, netconvert, netgenerate)
    
    Returns:
        Version string or None if tool not found
    """
    try:
        result = subprocess.run(
            [tool_name, "--version"],
            capture_output=True,
            text=True,
            timeout=5
        )
        
        if result.returncode == 0:
            # Parse version from first line
            # Example: "Eclipse SUMO sumo 1.27.1"
            first_line = result.stdout.strip().split('\n')[0]
            parts = first_line.split()
            if len(parts) >= 3:
                # Version is typically the last part of first line
                return parts[-1]
        
        return None
    except (subprocess.TimeoutExpired, FileNotFoundError, Exception):
        return None


def get_traci_version() -> Optional[str]:
    """
    Get TraCI library version.
    
    Returns:
        Version string or None if not importable
    """
    try:
        import traci
        # Try to get version from package metadata first
        try:
            import importlib.metadata
            version = importlib.metadata.version('traci')
            if version and version != '0.0.0':
                return version
        except (importlib.metadata.PackageNotFoundError, Exception):
            pass
        
        # Try __version__ attribute
        version = getattr(traci, '__version__', None)
        if version and version != '0.0.0':
            return version
        
        # TraCI doesn't have reliable version, return UNKNOWN
        return 'UNKNOWN'
    except ImportError:
        return None


def get_sumolib_version() -> Optional[str]:
    """
    Get sumolib library version.
    
    Returns:
        Version string or None if not importable
    """
    try:
        import sumolib
        # Try to get version from package metadata first
        try:
            import importlib.metadata
            version = importlib.metadata.version('sumolib')
            if version and version != '0.0.0':
                return version
        except (importlib.metadata.PackageNotFoundError, Exception):
            pass
        
        # Try __version__ attribute
        version = getattr(sumolib, '__version__', None)
        if version:
            return version
        
        # sumolib doesn't have reliable version, return UNKNOWN
        return 'UNKNOWN'
    except ImportError:
        return None


def check_sumo_environment() -> SumoEnvironment:
    """
    Check SUMO environment and return version information.
    
    Returns:
        SumoEnvironment with all version information
    
    Raises:
        SumoNotFoundError: If SUMO is not installed or not properly configured
    """
    # Locate SUMO installation
    sumo_home = locate_sumo_home()
    
    if not sumo_home:
        raise SumoNotFoundError(
            "SUMO installation not found. "
            "Please install SUMO from https://sumo.dlr.de/docs/Downloads.php "
            "and set the SUMO_HOME environment variable to the installation directory. "
            "For Windows: Download the installer from the official SUMO website, "
            "install it, then set SUMO_HOME in System Properties → Environment Variables."
        )
    
    # Add SUMO tools to PATH if not already there
    tools_dir = sumo_home / "bin"
    if tools_dir.exists():
        current_path = os.environ.get('PATH', '')
        if str(tools_dir) not in current_path:
            os.environ['PATH'] = f"{tools_dir}{os.pathsep}{current_path}"
    
    # Add SUMO tools/python to sys.path for traci/sumolib imports
    python_tools_dir = sumo_home / "tools"
    if python_tools_dir.exists() and str(python_tools_dir) not in sys.path:
        sys.path.append(str(python_tools_dir))
    
    # Get versions of all required tools
    sumo_version = get_tool_version("sumo")
    sumo_gui_version = get_tool_version("sumo-gui")
    netconvert_version = get_tool_version("netconvert")
    netgenerate_version = get_tool_version("netgenerate")
    
    if not sumo_version:
        raise SumoNotFoundError(
            f"SUMO executable not found in {sumo_home}. "
            "Please verify SUMO is properly installed and SUMO_HOME points to the correct directory."
        )
    
    # Get Python library versions
    traci_version = get_traci_version()
    sumolib_version = get_sumolib_version()
    
    if not traci_version:
        raise SumoNotFoundError(
            f"TraCI Python library not found. "
            f"SUMO_HOME is set to {sumo_home}. "
            f"Expected to find traci at {python_tools_dir}. "
            "Please verify SUMO installation includes the Python tools."
        )
    
    return SumoEnvironment(
        sumo_home=sumo_home,
        sumo_version=sumo_version or "UNKNOWN",
        sumo_gui_version=sumo_gui_version or "not_found",
        netconvert_version=netconvert_version or "UNKNOWN",
        netgenerate_version=netgenerate_version or "UNKNOWN",
        traci_version=traci_version or "UNKNOWN",
        sumolib_version=sumolib_version or "UNKNOWN",
        tools_on_path=sumo_version is not None
    )


def ensure_sumo_available() -> SumoEnvironment:
    """
    Ensure SUMO is available and return environment info.
    
    Convenience function that checks environment and raises
    detailed error if SUMO is not available.
    
    Returns:
        SumoEnvironment with all version information
    
    Raises:
        SumoNotFoundError: If SUMO is not properly configured
    """
    return check_sumo_environment()
