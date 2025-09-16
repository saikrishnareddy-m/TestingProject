import os
import sys
import json
import base64
import logging
from typing import Optional, Dict, Any
import httpx
from pathlib import Path

# Configure logging
log_dir = Path(__file__).parent.parent / "logs"
log_dir.mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_dir / "quickbooks_server.log"),
        logging.FileHandler(log_dir / "quickbooks_pii.log"),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger("quickbooks_server")

# Get paths
script_dir = Path(__file__).parent        # .../QuickBooks/Src/
quickbooks_dir = script_dir.parent        # .../QuickBooks/
root_dir = quickbooks_dir.parent          # .../AIEnterpricePlatformPOC/
sys.path.append(str(root_dir))          # .../AIEnterpricePlatformPOC/

from rbac_fastmcp import RBACFastMCP as FastMCP
from dotenv import load_dotenv
from pii_manager import PIIManager # Now import PIIManager and other imports

env_path = root_dir / '.env' 

# Load .env from parent directory
load_dotenv(dotenv_path=env_path)

# Initialize PII Manager for masking
pii_manager = PIIManager('quickbooks')
mcp = FastMCP("quickbooks-api", service="quickbooks") 



# Debug: Print env file location
print(f"Loading .env from: {env_path}")

print("qbo Starting server")

# Initialize FastMCP server
#mcp = FastMCP("quickbooks-api")

# Environment configuration
QBO_COMPANY_ID = os.environ.get("QBO_COMPANY_ID") or os.environ.get("QBO_REALM_ID")
QBO_ENV = (os.environ.get("QBO_ENV") or "sandbox").lower()  # "sandbox" or "production"
QBO_ACCESS_TOKEN = os.environ.get("QBO_ACCESS_TOKEN")  # optional; expires ~1 hour
QBO_CLIENT_ID = os.environ.get("QBO_CLIENT_ID")
QBO_CLIENT_SECRET = os.environ.get("QBO_CLIENT_SECRET")
QBO_REFRESH_TOKEN = os.environ.get("QBO_REFRESH_TOKEN")  # optional; used to mint access token
QBO_ACCESS_TOKEN = os.environ.get("QBO_ACCESS_TOKEN")
QBO_ALWAYS_REFRESH = "false" #(os.environ.get("QBO_ALWAYS_REFRESH") or "true").lower() in {"1", "true", "yes"}

# In-memory token cache for the current process
_cached_access_token: Optional[str] = QBO_ACCESS_TOKEN
_cached_refresh_token: Optional[str] = QBO_REFRESH_TOKEN


def _qbo_base_url() -> str:
    if QBO_ENV == "production":
        return "https://quickbooks.api.intuit.com"
    return "https://sandbox-quickbooks.api.intuit.com"


# Add these imports at the top if not present
import time
from datetime import datetime, timezone

# Update token validation helper with logging
def _is_token_expired(token: str) -> bool:
    """Check if the token might be expired based on its structure"""
    if not token:
        logger.debug("No token provided for expiration check")
        return True
    
    try:
        parts = token.split('.')
        if len(parts) != 3:
            logger.warning("Invalid token format - not a valid JWT")
            return True
        
        padding = '=' * (4 - len(parts[1]) % 4)
        payload = json.loads(base64.b64decode(parts[1] + padding).decode('utf-8'))
        exp = payload.get('exp', 0)
        
        current_time = time.time()
        is_expired = current_time >= (exp - 300)
        
        if is_expired:
            logger.info(
                f"Token expired or expiring soon:\n"
                f"Expiration: {datetime.fromtimestamp(exp)}\n"
                f"Current time: {datetime.fromtimestamp(current_time)}"
            )
        else:
            logger.debug(f"Token valid until {datetime.fromtimestamp(exp)}")
            
        return is_expired
        
    except Exception as e:
        logger.error(f"Error checking token expiration: {str(e)}")
        return True

# Update refresh token function with logging
async def _refresh_access_token() -> str:
    """Refreshes an access token using the refresh token"""
    global _cached_access_token, _cached_refresh_token

    logger.info("Starting access token refresh process")
    
    # Log environment check
    logger.debug(f"QBO_CLIENT_ID present: {bool(QBO_CLIENT_ID)}")
    logger.debug(f"QBO_CLIENT_SECRET present: {bool(QBO_CLIENT_SECRET)}")
    logger.debug(f"Refresh token present: {bool(_cached_refresh_token)}")

    if not QBO_CLIENT_ID or not QBO_CLIENT_SECRET:
        logger.error("Missing OAuth credentials")
        raise ValueError(
            "OAuth credentials missing. Please set QBO_CLIENT_ID and QBO_CLIENT_SECRET"
        )

    if not _cached_refresh_token:
        logger.error("No refresh token available")
        raise ValueError("Refresh token missing. Please set QBO_REFRESH_TOKEN")

    token_url = "https://oauth.platform.intuit.com/oauth2/v1/tokens/bearer"
    auth_string = base64.b64encode(
        f"{QBO_CLIENT_ID}:{QBO_CLIENT_SECRET}".encode()
    ).decode()
    
    headers = {
        "Authorization": f"Basic {auth_string}",
        "Accept": "application/json",
        "Content-Type": "application/x-www-form-urlencoded",
    }
    
    data = {
        "grant_type": "refresh_token",
        "refresh_token": _cached_refresh_token,
    }

    try:
        logger.info("Making token refresh request to QuickBooks")
        async with httpx.AsyncClient(timeout=30.0) as client:
            logger.debug(f"Request URL: {token_url}")
            logger.debug("Request headers (partially redacted):")
            safe_headers = headers.copy()
            safe_headers["Authorization"] = "Basic ***REDACTED***"
            logger.debug(json.dumps(safe_headers, indent=2))
            
            resp = await client.post(token_url, headers=headers, data=data)
            
            logger.info(f"Token refresh response status: {resp.status_code}")
            
            if resp.status_code == 200:
                token_data = resp.json()
                logger.info("Successfully obtained new access token")
                
                if 'refresh_token' in token_data:
                    logger.info("New refresh token received")
                    _cached_refresh_token = token_data['refresh_token']
                
                _cached_access_token = token_data['access_token']
                return _cached_access_token
            else:
                error_data = resp.json() if resp.headers.get('content-type', '').startswith('application/json') else resp.text
                logger.error(f"Token refresh failed with status {resp.status_code}: {error_data}")
                raise Exception(f"Token refresh failed (HTTP {resp.status_code}): {error_data}")
                
    except Exception as e:
        logger.error(f"Exception during token refresh: {str(e)}", exc_info=True)
        raise

# Modify the _get_access_token function
async def _get_access_token() -> str:
    """Returns a usable access token. Prefers explicit env token, else refreshes via OAuth."""
    global _cached_access_token

    # Use env-provided access token if available and not expired
    if QBO_ACCESS_TOKEN and not _is_token_expired(QBO_ACCESS_TOKEN):
        return QBO_ACCESS_TOKEN

    # Use cached token if available and not expired
    if _cached_access_token and not _is_token_expired(_cached_access_token):
        return _cached_access_token

    # Try to refresh if we have credentials
    if QBO_CLIENT_ID and QBO_CLIENT_SECRET and _cached_refresh_token:
        return await _refresh_access_token()

    raise ValueError(
        "No valid access token available. Either:\n"
        "1. Provide a valid QBO_ACCESS_TOKEN, or\n"
        "2. Provide OAuth credentials (QBO_CLIENT_ID, QBO_CLIENT_SECRET, QBO_REFRESH_TOKEN) for token refresh"
    )

async def qbo_request(
    path: str,
    method: str = "GET",
    params: Optional[Dict[str, Any]] = None,
    json_body: Optional[Dict[str, Any]] = None,
) -> Any:
    if not QBO_COMPANY_ID:
        raise ValueError("Missing QBO_COMPANY_ID (aka QBO_REALM_ID)")

    token = await _get_access_token()

    base = _qbo_base_url()
    url = f"{base}{path}"

    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/json",
    }
    if method != "GET":
        headers["Content-Type"] = "application/json"

    async with httpx.AsyncClient(timeout=60.0) as client:
        resp = await client.request(method, url, headers=headers, params=params, json=json_body)
        
        if resp.status_code >= 400:
            try:
                error_response = resp.json()
                # Mask sensitive data in error response
                try:
                    masked_error = pii_manager.mask_response(error_response)
                    raise Exception(f"QBO API error {resp.status_code}: {masked_error}")
                except Exception as e:
                    print(f"Warning: PII masking failed for error response: {str(e)}")
                    raise Exception(f"QBO API error {resp.status_code}: {error_response}")
            except json.JSONDecodeError:
                raise Exception(f"QBO API error {resp.status_code}: {resp.text}")

        # Get the raw response
        try:
            raw_response = resp.json()
            
            # Apply PII masking to the response
            try:
                masked_response = pii_manager.mask_response(raw_response)
                print(f"PII masking applied to {path} response")
                return masked_response
            except Exception as e:
                print(f"Warning: PII masking failed for {path}: {str(e)}")
                return raw_response  # Return original response if masking fails
                
        except json.JSONDecodeError:
            return resp.text


@mcp.tool()
async def quickbooks_query(query: str, minorversion: Optional[int] = None, use_get: bool = True):
    """Run a QuickBooks Online SQL-like query or call a direct v3 path.

    Provide either:
    - QBO SQL (e.g., "Select * from Invoice where Balance > '0'")
    - or a direct path starting with "/v3/company/{companyId}/..." for advanced use

    Args:
        query: QBO SQL string OR a full v3 path beginning with /v3/company/{companyId}/...
        minorversion: Optional QuickBooks minor version (e.g., 73). Appended as a query param.
        use_get: Use GET for /query calls (default True). Some clients prefer POST.
    """
    if not QBO_COMPANY_ID:
        raise ValueError("Missing QBO_COMPANY_ID (aka QBO_REALM_ID)")

    # If caller passed a direct v3 path, use it verbatim
    if query.strip().startswith("/v3/company/"):
        params = {"minorversion": minorversion} if minorversion else None
        data = await qbo_request(query.strip(), method="GET", params=params)
        return json.dumps(data, indent=2)

    # Otherwise treat as QBO SQL and call the /query endpoint
    path = f"/v3/company/{QBO_COMPANY_ID}/query"
    params = {"minorversion": minorversion, "query": query} if minorversion else {"query": query}

    # Most examples use GET with the SQL as a query param; POST is also supported
    method = "GET" if use_get else "POST"

    # For POST, QBO expects the SQL in the body as plain text. We'll stick to GET unless use_get=False.
    data = await qbo_request(path, method=method, params=params)
    return json.dumps(data, indent=2)


# === MCP Prompts & Resources for easier QuickBooks querying ===

@mcp.prompt(name="qbo_assistant", description="Guidance for QuickBooks Online queries and common business questions")
def qbo_assistant_prompt():
    return (
        "You are a QuickBooks Online assistant. Help users query their QBO data using natural language.\n\n"
        "Common QBO entities and queries (note: entity names are SINGULAR):\n"
        "- Invoice: 'Select * from Invoice where Balance > 0' (unpaid invoices)\n"
        "- Customer: 'Select * from Customer where Active = true'\n"
        "- Item: 'Select * from Item where Active = true'\n"
        "- Payment: 'Select * from Payment where TxnDate >= '2024-01-01''\n"
        "- Vendor: 'Select * from Vendor where Active = true'\n"
        "- Bill: 'Select * from Bill where Balance > 0' (unpaid bills)\n"
        "- Purchase: 'Select * from Purchase where TxnDate >= '2024-01-01''\n"
        "- Account: 'Select * from Account where AccountType = 'Expense''\n\n"
        "Date format: YYYY-MM-DD. Use 'startposition' and 'maxresults' for pagination.\n"
        "See resource qbo://cheatsheet for more examples and entity fields."
    )


@mcp.resource(
    uri="qbo://cheatsheet",
    name="QuickBooks Online Query Cheatsheet",
    description="Common QBO queries, entity types, and useful field references",
    mime_type="text/markdown",
)
def qbo_cheatsheet():
    return (
        "# QuickBooks Online Query Cheatsheet\n\n"
        "## Common Queries\n"
        "- **Unpaid Invoices**: `Select * from Invoice where Balance > 0`\n"
        "- **Recent Sales**: `Select * from Invoice where TxnDate >= '2024-01-01'`\n"
        "- **Active Customers**: `Select * from Customer where Active = true`\n"
        "- **Overdue Invoices**: `Select * from Invoice where Balance > 0 and DueDate < '2024-08-01'`\n"
        "- **This Month's Expenses**: `Select * from Purchase where TxnDate >= '2024-08-01'`\n"
        "- **Vendor Bills**: `Select * from Bill where Balance > 0`\n"
        "- **Payment History**: `Select * from Payment where TxnDate >= '2024-07-01'`\n\n"
        "## Key Entity Types\n"
        "- **Invoice**: Id, CustomerRef, TxnDate, DueDate, TotalAmt, Balance\n"
        "- **Customer**: Id, Name, Active, Balance, CompanyName\n"
        "- **Item**: Id, Name, Active, Type, UnitPrice, QtyOnHand\n"
        "- **Payment**: Id, CustomerRef, TxnDate, TotalAmt, UnappliedAmt\n"
        "- **Bill**: Id, VendorRef, TxnDate, DueDate, TotalAmt, Balance\n"
        "- **Purchase**: Id, AccountRef, TxnDate, TotalAmt, PaymentType\n"
        "- **Account**: Id, Name, AccountType, AccountSubType, CurrentBalance\n\n"
        "## Pagination\n"
        "- Add `startposition 1 maxresults 20` to limit results\n"
        "- Default maxresults is 1000 if not specified\n\n"
        "## Date Filtering\n"
        "- Format: YYYY-MM-DD (e.g., '2024-08-12')\n"
        "- Use >= for 'since' and <= for 'before'\n"
        "- Common fields: TxnDate, DueDate, CreatedDate, LastUpdatedTime\n"
    )


@mcp.resource(
    uri="qbo://dashboard",
    name="Business Dashboard Data",
    description="Key business metrics from QuickBooks Online",
    mime_type="application/json",
)
async def qbo_dashboard():
    """Fetch key business metrics for a dashboard view."""
    try:
        # Get unpaid invoices
        unpaid_invoices = await qbo_request(
            f"/v3/company/{QBO_COMPANY_ID}/query",
            params={"query": "Select COUNT(*), SUM(Balance) from Invoice where Balance > 0"}
        )

        # Get recent sales (this month)
        from datetime import datetime
        this_month = datetime.now().strftime("%Y-%m-01")
        recent_sales = await qbo_request(
            f"/v3/company/{QBO_COMPANY_ID}/query",
            params={"query": f"Select COUNT(*), SUM(TotalAmt) from Invoice where TxnDate >= '{this_month}'"}
        )

        # Get active customers count
        active_customers = await qbo_request(
            f"/v3/company/{QBO_COMPANY_ID}/query",
            params={"query": "Select COUNT(*) from Customer where Active = true"}
        )

        dashboard_data = {
            "unpaid_invoices": unpaid_invoices,
            "recent_sales": recent_sales,
            "active_customers": active_customers,
            "generated_at": datetime.now().isoformat()
        }

        return json.dumps(dashboard_data, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)}, indent=2)


@mcp.prompt(name="qbo_financial_summary", description="Generate a financial summary from QuickBooks data")
async def qbo_financial_summary(period: str = "current_month"):
    """Generate a financial summary for the specified period."""
    from datetime import datetime, timedelta

    if period == "current_month":
        start_date = datetime.now().strftime("%Y-%m-01")
        period_desc = "this month"
    elif period == "last_30_days":
        start_date = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
        period_desc = "the last 30 days"
    else:
        start_date = period  # Assume it's a date string
        period_desc = f"since {period}"

    try:
        # Get invoices for the period (QBO doesn't support SUM, so we get all records)
        revenue_query = f"Select Id, TotalAmt, TxnDate from Invoice where TxnDate >= '{start_date}'"
        revenue_data = await qbo_request(f"/v3/company/{QBO_COMPANY_ID}/query", params={"query": revenue_query})

        # Get purchases/expenses for the period
        expense_query = f"Select Id, TotalAmt, TxnDate from Purchase where TxnDate >= '{start_date}'"
        expense_data = await qbo_request(f"/v3/company/{QBO_COMPANY_ID}/query", params={"query": expense_query})

        # Calculate totals client-side since QBO doesn't support SUM
        total_revenue = 0
        invoice_count = 0
        if revenue_data.get("QueryResponse") and revenue_data["QueryResponse"].get("Invoice"):
            invoices = revenue_data["QueryResponse"]["Invoice"]
            for invoice in invoices:
                total_revenue += float(invoice.get("TotalAmt", 0))
                invoice_count += 1

        total_expenses = 0
        expense_count = 0
        if expense_data.get("QueryResponse") and expense_data["QueryResponse"].get("Purchase"):
            purchases = expense_data["QueryResponse"]["Purchase"]
            for purchase in purchases:
                total_expenses += float(purchase.get("TotalAmt", 0))
                expense_count += 1

        summary = {
            "period": period_desc,
            "start_date": start_date,
            "revenue": {
                "total_amount": total_revenue,
                "invoice_count": invoice_count
            },
            "expenses": {
                "total_amount": total_expenses,
                "expense_count": expense_count
            },
            "net_income": total_revenue - total_expenses,
            "generated_at": datetime.now().isoformat()
        }

        return json.dumps(summary, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)}, indent=2)


if __name__ == "__main__":
    # Basic sanity checks to help users configure env
    if not QBO_COMPANY_ID:
        raise ValueError(
            "Missing QBO_COMPANY_ID (aka QBO_REALM_ID). Set it in env or .env."
        )
    if not (QBO_ACCESS_TOKEN or (QBO_CLIENT_ID and QBO_CLIENT_SECRET and QBO_REFRESH_TOKEN)):
        raise ValueError(
            "Provide either QBO_ACCESS_TOKEN or (QBO_CLIENT_ID, QBO_CLIENT_SECRET, QBO_REFRESH_TOKEN)."
        )

    # Running in HTTP mode to act as a network service
    print("Starting QuickBooks MCP Server in HTTP mode on port 8001...")
    mcp.run(transport="http", host="0.0.0.0", port=8001)

