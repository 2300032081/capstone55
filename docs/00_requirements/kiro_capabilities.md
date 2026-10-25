# Kiro IDE Capabilities for ROBO-28

**Workspace:** `d:\ROBO-28-v2`

**Date:** 2026-10-25

## Available Kiro Features

### Confirmed Present
- ✅ **Command Execution** (PowerShell on Windows)
- ✅ **File Operations** (read, write, edit, create, delete)
- ✅ **Directory Structure Management**
- ✅ **Steering Files** (.kiro/steering/ for project-wide rules)
- ✅ **Hooks** (.kiro/hooks/ for automation)
- ✅ **Git Integration** (repository operations)
- ✅ **Specs** (structured requirements → design → tasks workflow)

### Not Assumed
- ❓ **MCP** (Model Context Protocol - configuration at .kiro/settings/mcp.json if needed)
- ❓ **Custom Agents** (can be created if needed)
- ❓ **Powers** (installable enhancement packages)

## Shell Configuration
- **Platform:** Windows (win32)
- **Shell:** PowerShell
- **Command Separator:** `;` (NOT `&&`)
- **Environment Variables:** `$env:VARNAME` syntax

## Critical Windows-Specific Notes
1. Long-running processes (e.g., `npm run dev`, SUMO GUI) must use background process management or explicit timeout settings.
2. Path separators: backslash `\` in native paths, forward slash `/` acceptable in many contexts.
3. PowerShell commands: no cmd.exe syntax (e.g., no `%TEMP%`, use `$env:TEMP`).

## Project Structure Initialized
```
d:\ROBO-28-v2\
├── .kiro\
│   └── steering\
│       └── robo28-global-rules.md
├── docs\
│   └── 00_requirements\       [this phase]
├── legacy\                     [read-only reference]
├── Capstone.zip               [untrusted reference]
├── ROBO-28_Actual_Project_Plan.docx
└── ROBO-28_Project_Plan.md.pdf
```

## Future Phase Directories (to be created as needed)
- `src/` — source code
- `data/` — datasets (raw, processed, results)
- `config/` — configuration files
- `scripts/` — utility scripts
- `tests/` — test code
- `results/` — experiment outputs
- `reports/` — documentation and reports
