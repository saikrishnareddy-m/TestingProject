# Virtual Environment Setup Guide

## Prerequisites
- Python 3.11 or higher
- `uv` package manager (already installed)

## Virtual Environment Setup

Your virtual environment has been set up successfully! Here's what was configured:

### Created Files
- `venv/` - Virtual environment directory with Python 3.11.13
- `activate.ps1` - PowerShell activation script
- `activate.bat` - Command Prompt activation script
- Updated `pyproject.toml` with proper configuration

### Installed Dependencies
- `mcp>=1.4.1` - Model Context Protocol library
- `httpx>=0.28.1` - HTTP client library
- `pyyaml>=6.0` - YAML parser
- `python-dotenv>=1.0.0` - Environment variable loader
- Additional dependencies automatically resolved

## How to Activate the Virtual Environment

### PowerShell (Recommended)
```powershell
.\activate.ps1
```

### Command Prompt
```cmd
activate.bat
```

### Manual Activation
```powershell
# PowerShell
.\venv\Scripts\Activate.ps1

# Command Prompt
venv\Scripts\activate.bat
```

## Verify Installation
After activation, you should see `(venv)` in your prompt. Test the setup:

```python
python -c "from mcp.server import Server; print('MCP Server ready!')"
```

## Available MCP Servers

### Harvest MCP Server
```bash
python Harvest\Src\harvest_mcp_server.py
```

### QuickBooks MCP Server
```bash
python QuickBooks\Src\quickbooks_mcp_server.py
```

## Configuration Files
- `Harvest\Config\` - Harvest server configuration
- `QuickBooks\Config\` - QuickBooks server configuration

## Project Structure
```
AIEnterpricePlatformPOC/
├── venv/                    # Virtual environment
├── Harvest/                 # Harvest MCP server
│   ├── Config/             # Configuration files
│   ├── Src/                # Source code
│   └── logs/               # Log files
├── QuickBooks/             # QuickBooks MCP server
│   ├── Config/             # Configuration files
│   ├── Src/                # Source code
│   └── logs/               # Log files
├── pyproject.toml          # Project configuration
├── activate.ps1            # PowerShell activation
├── activate.bat            # Batch activation
└── SETUP.md               # This file
```

## Notes
- The old `.venv` directory had permission issues and couldn't be removed
- New virtual environment is located at `venv/`
- Use `uv` for any additional package management
- All dependencies are locked in `uv.lock`

## Troubleshooting
If you encounter issues:
1. Ensure Python 3.11+ is installed
2. Try running commands as administrator if needed
3. Recreate virtual environment: `uv venv --clear venv-new`
