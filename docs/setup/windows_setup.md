# ROBO-28 Windows Setup Guide

**Environment:** Windows 10/11  
**Python:** 3.11.9  
**SUMO:** 1.27.1  
**Last Updated:** 2026-10-25

## Overview

This guide walks through setting up the complete ROBO-28 development environment on Windows, including Python, SUMO, and all required dependencies.

## Prerequisites

- Windows 10 or Windows 11
- Administrator access (for installing SUMO and setting environment variables)
- ~500 MB disk space for SUMO
- ~1 GB disk space for Python packages

## Step 1: Install Python 3.11+

### Check if Python is installed

```powershell
python --version
```

If Python 3.11 or higher is installed, skip to Step 2.

### Install Python

1. Download Python 3.11.9 from https://www.python.org/downloads/
2. Run installer
3. **Important:** Check "Add Python to PATH"
4. Choose "Install Now"
5. Verify installation:

```powershell
python --version
# Should show: Python 3.11.9
```

## Step 2: Install SUMO

### Download SUMO

1. Visit https://sumo.dlr.de/docs/Downloads.php
2. Download the latest Windows installer (64-bit)
   - **Current version:** 1.27.1
   - File: `sumo-win64-1.27.1.msi` or similar

### Install SUMO

1. Run the `.msi` installer
2. Accept the license
3. Choose installation directory (default: `C:\Program Files (x86)\Eclipse\Sumo`)
4. Complete installation

### Set SUMO_HOME Environment Variable

#### Temporary (current PowerShell session only):

```powershell
$env:SUMO_HOME = "C:\Program Files (x86)\Eclipse\Sumo"
```

#### Permanent (recommended):

1. Open **System Properties**:
   - Right-click "This PC" → Properties
   - Click "Advanced system settings"
   - Click "Environment Variables"

2. Under **System variables** (or User variables), click **New**:
   - Variable name: `SUMO_HOME`
   - Variable value: `C:\Program Files (x86)\Eclipse\Sumo`
   - Click OK

3. Edit the **PATH** variable:
   - Select "Path" → Click "Edit"
   - Click "New"
   - Add: `%SUMO_HOME%\bin`
   - Click OK

4. **Restart PowerShell** for changes to take effect

### Verify SUMO Installation

```powershell
# Check SUMO_HOME is set
$env:SUMO_HOME
# Should show: C:\Program Files (x86)\Eclipse\Sumo

# Check SUMO tools are available
sumo --version
sumo-gui --version
netconvert --version
netgenerate --version
```

All commands should show version **1.27.1**.

## Step 3: Clone Repository and Create Virtual Environment

### Clone or navigate to project

```powershell
cd D:\ROBO-28-v2
```

For a clean-room check, clone the repository into a temporary directory and run the remaining commands there. Use Python 3.11 for the pinned Windows requirements. PyArrow is required for NGSIM Parquet files.

### Create virtual environment

```powershell
python -m venv venv
```

### Activate virtual environment

```powershell
.\venv\Scripts\Activate.ps1
```

You should see `(venv)` prefix in your prompt.

### Upgrade pip

```powershell
python -m pip install --upgrade pip
```

## Step 4: Install Python Dependencies

### Install from requirements

```powershell
pip install -r requirements.txt
```

This installs:
- pyyaml 6.0.3
- pydantic 2.14.1
- pandas 3.1.0
- numpy 2.4.6
- scipy 1.17.1
- matplotlib 3.11.2
- seaborn 0.13.2
- optuna 5.0.0
- pytest 9.1.1
- pytest-cov 7.1.0
- plus dependencies

Use the `traci` and `sumolib` modules bundled with the SUMO installation. The project locates them through `SUMO_HOME`.

## Step 5: Verify Environment

Run the environment verification script:

```powershell
python scripts/verify_environment.py
```

Or use the CLI command:

```powershell
python -m src.cli.main env check
```

Expected output:
```
======================================================================
ENVIRONMENT CHECK RESULTS
======================================================================
Component            Status     Version         Message
----------------------------------------------------------------------
python               PASS       3.11.9          Python 3.11.9 meets require...
sumo                 PASS       1.27.1          sumo 1.27.1 available
sumo-gui             PASS       1.27.1          sumo-gui 1.27.1 available
netconvert           PASS       1.27.1          netconvert 1.27.1 available
netgenerate          PASS       1.27.1          netgenerate 1.27.1 available
traci                PASS       0.0.0           traci 0.0.0 importable
sumolib              PASS       1.27.1          sumolib 1.27.1 importable
pandas               PASS       3.1.0           pandas 3.1.0 importable
...
======================================================================
SUMMARY
======================================================================
  PASS: 16
[PASS] All environment checks passed
```

## Step 6: Run Tests

Run unit tests:

```powershell
pytest tests/unit -v
```

Run integration tests (requires SUMO):

```powershell
pytest tests/integration -v
```

Run all tests:

```powershell
pytest tests/unit tests/integration -v
```

## Testing SUMO GUI

To test that SUMO GUI works:

```powershell
sumo-gui -c tests\fixtures\mini_sumo\mini.sumocfg
```

This should open the SUMO GUI with a minimal test scenario. Click the "Play" button to run the simulation.

## Troubleshooting

### Issue: SUMO_HOME not set

**Symptom:**
```
sumo: The term 'sumo' is not recognized...
```

**Solution:**
1. Set SUMO_HOME as described in Step 2
2. Add `%SUMO_HOME%\bin` to PATH
3. Restart PowerShell
4. Verify: `$env:SUMO_HOME`

---

### Issue: TraCI import error

**Symptom:**
```python
ImportError: No module named 'traci'
```

**Solution:**
1. Verify SUMO_HOME is set: `$env:SUMO_HOME`
2. Check that `$env:SUMO_HOME\tools` directory exists
3. The Python code should automatically add `tools` to sys.path
4. If problem persists, manually verify:
   ```powershell
   python -c "import sys; sys.path.append(r'C:\Program Files (x86)\Eclipse\Sumo\tools'); import traci; print(traci.__version__)"
   ```

---

### Issue: sumo-gui not opening

**Symptom:**
- GUI window does not appear
- Process hangs

**Solution:**
1. Ensure you're not running in a remote/headless session
2. Check Windows Display settings
3. Try running `sumo` (command-line) first to verify simulation works
4. Update graphics drivers

---

### Issue: Version mismatch between SUMO and TraCI

**Symptom:**
```
TraCI version mismatch
```

**Solution:**
1. Verify SUMO version: `sumo --version`
2. Verify traci version:
   ```powershell
   python -c "import sys; sys.path.append(r'$env:SUMO_HOME\tools'); import traci; print(traci.__version__)"
   ```
3. Both should be from SUMO 1.27.1
4. If mismatch, reinstall SUMO

---

### Issue: Port conflicts

**Symptom:**
```
TraCI: Could not connect
Port already in use
```

**Solution:**
1. TraCI automatically finds free ports (starting from 8813)
2. If persistent, check for processes using ports:
   ```powershell
   netstat -ano | findstr "8813"
   ```
3. Kill conflicting process or reboot

---

### Issue: Antivirus blocking SUMO

**Symptom:**
- SUMO process terminates immediately
- File access denied errors

**Solution:**
1. Add SUMO installation directory to antivirus exceptions
2. Add Python venv directory to exceptions
3. Temporarily disable antivirus to test
4. Common false-positive with Avast, Windows Defender

---

### Issue: Python package installation fails

**Symptom:**
```
ERROR: Could not install packages...
```

**Solution:**
1. Ensure pip is up to date: `python -m pip install --upgrade pip`
2. Try installing packages one by one to identify problem package
3. Check internet connection
4. If behind corporate proxy, configure pip proxy settings

---

## Version Information

This setup was verified with:

- **Python:** 3.11.9
- **SUMO:** 1.27.1
- **traci:** 0.0.0 (from SUMO 1.27.1)
- **sumolib:** 1.27.1
- **pyyaml:** 6.0.3
- **pydantic:** 2.14.1
- **pandas:** 3.1.0
- **numpy:** 2.4.6
- **scipy:** 1.17.1
- **matplotlib:** 3.11.2
- **seaborn:** 0.13.2
- **optuna:** 5.0.0
- **pytest:** 9.1.1

## Clean-room pipeline verification

Run the synthetic verification pipeline from the repository root after the environment check. On a fresh setup it generates the sensitivity report before calibration. A resume validates the saved artifact hashes and reuses eligible outputs.

```powershell
python -m src.cli.main pipeline run --dataset sumo_example --config configs/experiments/pipeline_sumo_example.yaml
python -m src.cli.main pipeline run --dataset sumo_example --config configs/experiments/pipeline_sumo_example.yaml --resume
```

For empirical verification, supply the original dataset files described in the provenance guide. Archived acceptance additionally needs the preserved split manifest, calibration closure, trajectory and telemetry evidence. [Data provenance](../data_provenance.md) · [Final acceptance](../../reports/FINAL_ACCEPTANCE.md)

## Next Steps

After successful environment setup:

1. Verify all tests pass: `pytest tests/ -v`
2. Proceed to **Prompt 3**: Baseline Simulation Setup
3. See `docs/cli.md` for available commands

## References

- SUMO Documentation: https://sumo.dlr.de/docs/
- SUMO Downloads: https://sumo.dlr.de/docs/Downloads.php
- TraCI Documentation: https://sumo.dlr.de/docs/TraCI.php
- Python Downloads: https://www.python.org/downloads/
