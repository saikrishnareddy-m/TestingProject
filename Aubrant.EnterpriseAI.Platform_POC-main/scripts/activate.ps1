# Activate the virtual environment for AI Enterprise Platform POC
Write-Host "Activating virtual environment..." -ForegroundColor Green
& .\venv\Scripts\Activate.ps1
Write-Host "Virtual environment activated!" -ForegroundColor Green
Write-Host ""
Write-Host "Available MCP servers:" -ForegroundColor Yellow
Write-Host "  - Harvest: python Harvest\Src\harvest_mcp_server.py" -ForegroundColor Cyan
Write-Host "  - QuickBooks: python QuickBooks\Src\quickbooks_mcp_server.py" -ForegroundColor Cyan
Write-Host ""
