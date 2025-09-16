@echo off
REM Activate the virtual environment for AI Enterprise Platform POC
echo Activating virtual environment...
call venv\Scripts\activate.bat
echo Virtual environment activated!
echo.
echo Available MCP servers:
echo   - Harvest: python Harvest\Src\harvest_mcp_server.py
echo   - QuickBooks: python QuickBooks\Src\quickbooks_mcp_server.py
echo.
