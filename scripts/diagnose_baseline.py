"""
Diagnose degenerate baseline behavior

Analyzes trip distributions and network state for sumo_example.
"""

import xml.etree.ElementTree as ET
from pathlib import Path
import sys
from collections import Counter

def diagnose_run(tripinfo_file: Path, summary_file: Path = None):
    """Analyze a simulation run for degeneracy"""
    
    if not tripinfo_file.exists():
        print(f"Error: {tripinfo_file} not found")
        return
    
    print("=" * 70)
    print(f"DIAGNOSING: {tripinfo_file}")
    print("=" * 70)
    print()
    
    # Parse tripinfo
    tree = ET.parse(tripinfo_file)
    root = tree.getroot()
    
    trips = []
    for trip_elem in root.findall('.//tripinfo'):
        trip = {
            'id': trip_elem.get('id'),
            'depart': float(trip_elem.get('depart', 0)),
            'arrival': float(trip_elem.get('arrival', 0)),
            'duration': float(trip_elem.get('duration', 0)),
            'routeLength': float(trip_elem.get('routeLength', 0)),
            'timeLoss': float(trip_elem.get('timeLoss', 0)),
        }
        trip['avgSpeed'] = trip['routeLength'] / trip['duration'] if trip['duration'] > 0 else 0
        trips.append(trip)
    
    print(f"Total trips: {len(trips)}")
    print()
    
    # Travel time distribution
    durations = [t['duration'] for t in trips]
    durations_sorted = sorted(durations)
    
    print("TRAVEL TIME DISTRIBUTION")
    print(f"  Min: {min(durations):.3f}s")
    print(f"  Median: {durations_sorted[len(durations)//2]:.3f}s")
    print(f"  Max: {max(durations):.3f}s")
    print(f"  Unique values: {len(set(durations))}")
    
    # Count frequency
    duration_counts = Counter(durations)
    most_common = duration_counts.most_common(5)
    print(f"  Most common values:")
    for val, count in most_common:
        print(f"    {val:.3f}s: {count} trips ({count/len(trips)*100:.1f}%)")
    print()
    
    # Time loss distribution
    time_losses = [t['timeLoss'] for t in trips]
    time_losses_sorted = sorted(time_losses)
    
    print("TIME LOSS DISTRIBUTION")
    print(f"  Min: {min(time_losses):.3f}s")
    print(f"  Median: {time_losses_sorted[len(time_losses)//2]:.3f}s")
    print(f"  Max: {max(time_losses):.3f}s")
    print(f"  Unique values: {len(set(time_losses))}")
    print()
    
    # Speed distribution
    speeds = [t['avgSpeed'] for t in trips]
    speeds_sorted = sorted(speeds)
    
    print("AVERAGE SPEED DISTRIBUTION")
    print(f"  Min: {min(speeds):.3f} m/s")
    print(f"  Median: {speeds_sorted[len(speeds)//2]:.3f} m/s")
    print(f"  Max: {max(speeds):.3f} m/s")
    print(f"  Unique values: {len(set(speeds))}")
    print()
    
    # Time headways (from departure times)
    depart_times = sorted([t['depart'] for t in trips])
    headways = [depart_times[i+1] - depart_times[i] for i in range(len(depart_times)-1)]
    
    if headways:
        print("TIME HEADWAY (departure intervals)")
        print(f"  Min: {min(headways):.3f}s")
        print(f"  Mean: {sum(headways)/len(headways):.3f}s")
        print(f"  Max: {max(headways):.3f}s")
        print()
    
    # Max simultaneous vehicles (approximate from overlapping trips)
    time_points = []
    for t in trips:
        time_points.append((t['depart'], 1))  # vehicle enters
        time_points.append((t['arrival'], -1))  # vehicle exits
    
    time_points.sort()
    
    current_count = 0
    max_count = 0
    for time, change in time_points:
        current_count += change
        max_count = max(max_count, current_count)
    
    print(f"MAX VEHICLES SIMULTANEOUSLY ON NETWORK: {max_count}")
    print()
    
    # Diagnosis
    print("=" * 70)
    print("DIAGNOSIS")
    print("=" * 70)
    print()
    
    if len(set(durations)) == 1:
        print("[!] DEGENERATE: All vehicles have identical travel time!")
        print()
        print("EXPLANATION:")
        print("  - Network has no congestion or capacity constraints")
        print("  - All vehicles travel at free-flow speed (no interactions)")
        print("  - Deterministic car-following (sigma=0.0)")
        print("  - Uniform departure rate (no temporal variation)")
        print()
        print("IMPLICATIONS FOR PARAMETER SENSITIVITY:")
        print("  - Car-following parameters (tau, accel, decel) have NO EFFECT")
        print("  - Vehicles never interact or influence each other")
        print("  - Calibration would be impossible (all parameters = same result)")
        print("  - Cannot measure variability or detect parameter changes")
        print()
        print("ROOT CAUSE:")
        print(f"  - Network capacity >> demand ({max_count} vehicles at most)")
        print(f"  - No bottlenecks or merge points")
        print(f"  - Constant headway ({sum(headways)/len(headways):.1f}s average)")
        print(f"  - Route length = {trips[0]['routeLength']:.0f}m")
        print(f"  - Free-flow speed = {trips[0]['routeLength']/trips[0]['duration']:.2f} m/s")
        print()
    elif len(set(durations)) < 10:
        print("[WARN] LOW VARIATION: Only {len(set(durations))} unique travel times")
        print("  Scenario may have insufficient complexity for calibration")
    else:
        print("[OK] Travel times show variation")
    
    return trips


if __name__ == "__main__":
    # Find most recent sumo_example run
    results_dir = Path("results/sumo_example")
    
    if not results_dir.exists():
        print("No results found. Run a simulation first.")
        sys.exit(1)
    
    # Get most recent run directory
    run_dirs = sorted([d for d in results_dir.iterdir() if d.is_dir()], 
                     key=lambda d: d.stat().st_mtime, 
                     reverse=True)
    
    if not run_dirs:
        print("No simulation runs found")
        sys.exit(1)
    
    recent_run = run_dirs[0]
    tripinfo_files = list(recent_run.glob("*tripinfo.xml"))
    
    if not tripinfo_files:
        print(f"No tripinfo file in {recent_run}")
        sys.exit(1)
    
    diagnose_run(tripinfo_files[0])
