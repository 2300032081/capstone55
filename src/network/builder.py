"""
SUMO Network Builder

Creates SUMO networks from explicit node/edge/connection specifications.
All networks are generated via netconvert from committed XML inputs.
"""

import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import List, Dict, Optional
from dataclasses import dataclass

from src.common.errors import Robo28Error


class NetworkBuildError(Robo28Error):
    """Error building SUMO network."""
    pass


@dataclass
class NetworkSpec:
    """Specification for building a SUMO network."""
    
    dataset_id: str
    nodes_xml: str  # XML content for nodes
    edges_xml: str  # XML content for edges
    connections_xml: Optional[str] = None  # Optional explicit connections
    types_xml: Optional[str] = None  # Optional edge types
    
    # Network parameters
    default_speed: float = 13.89  # m/s (~50 km/h)
    default_lanes: int = 1
    lane_width: float = 3.2  # meters
    
    # Generation parameters
    seed: int = 42
    
    # Metadata
    description: str = ""
    assumptions: List[str] = None
    
    def __post_init__(self):
        if self.assumptions is None:
            self.assumptions = []


def build_network(
    spec: NetworkSpec,
    output_dir: Path,
    network_filename: str = "network.net.xml"
) -> Path:
    """
    Build SUMO network from specification using netconvert.
    
    Args:
        spec: Network specification
        output_dir: Directory to write files
        network_filename: Output network filename
        
    Returns:
        Path to generated network file
        
    Raises:
        NetworkBuildError: If network generation fails
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Write input XMLs
    nodes_file = output_dir / "nodes.nod.xml"
    edges_file = output_dir / "edges.edg.xml"
    
    with open(nodes_file, 'w', encoding='utf-8') as f:
        f.write(spec.nodes_xml)
    
    with open(edges_file, 'w', encoding='utf-8') as f:
        f.write(spec.edges_xml)
    
    # Optional files
    connections_file = None
    if spec.connections_xml:
        connections_file = output_dir / "connections.con.xml"
        with open(connections_file, 'w', encoding='utf-8') as f:
            f.write(spec.connections_xml)
    
    types_file = None
    if spec.types_xml:
        types_file = output_dir / "types.typ.xml"
        with open(types_file, 'w', encoding='utf-8') as f:
            f.write(spec.types_xml)
    
    # Build netconvert command
    network_file = output_dir / network_filename
    
    cmd = [
        "netconvert",
        "--node-files", str(nodes_file),
        "--edge-files", str(edges_file),
        "--output-file", str(network_file),
        "--no-turnarounds", "true",
        f"--default.speed={spec.default_speed}",
        f"--default.lanewidth={spec.lane_width}"
    ]
    
    if connections_file:
        cmd.extend(["--connection-files", str(connections_file)])
    
    if types_file:
        cmd.extend(["--type-files", str(types_file)])
    
    # Run netconvert
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=60
        )
        
        if result.returncode != 0:
            raise NetworkBuildError(
                f"netconvert failed for {spec.dataset_id}: {result.stderr}",
                details={
                    "command": " ".join(cmd),
                    "stderr": result.stderr,
                    "stdout": result.stdout
                }
            )
        
        if not network_file.exists():
            raise NetworkBuildError(
                f"Network file not created: {network_file}",
                details={"command": " ".join(cmd)}
            )
        
        return network_file
    
    except subprocess.TimeoutExpired:
        raise NetworkBuildError(
            f"netconvert timed out for {spec.dataset_id}",
            details={"command": " ".join(cmd)}
        )
    except FileNotFoundError:
        raise NetworkBuildError(
            "netconvert not found. Is SUMO installed and in PATH?",
            details={"command": cmd[0]}
        )


def validate_network_xml(network_file: Path) -> bool:
    """
    Validate that network file is well-formed XML.
    
    Args:
        network_file: Path to network file
        
    Returns:
        True if valid
        
    Raises:
        NetworkBuildError: If invalid
    """
    try:
        tree = ET.parse(network_file)
        root = tree.getroot()
        
        if root.tag != "net":
            raise NetworkBuildError(
                f"Invalid network file: root tag is '{root.tag}', expected 'net'",
                details={"file": str(network_file)}
            )
        
        return True
    
    except ET.ParseError as e:
        raise NetworkBuildError(
            f"Network file is not valid XML: {e}",
            details={"file": str(network_file)}
        )


def get_network_info(network_file: Path) -> Dict:
    """
    Extract basic information from network file.
    
    Args:
        network_file: Path to network file
        
    Returns:
        Dict with network info (num_nodes, num_edges, etc.)
    """
    tree = ET.parse(network_file)
    root = tree.getroot()
    
    nodes = root.findall(".//junction[@type='priority']") + root.findall(".//junction[@type='traffic_light']")
    edges = root.findall(".//edge[@function='normal']")
    
    # Count total lanes
    total_lanes = 0
    for edge in edges:
        lanes = edge.findall("lane")
        total_lanes += len(lanes)
    
    return {
        "num_nodes": len(nodes),
        "num_edges": len(edges),
        "num_lanes": total_lanes,
        "file": str(network_file),
        "size_bytes": network_file.stat().st_size
    }
