import os
import sys
import json
import httpx
from datetime import datetime, timedelta
from pathlib import Path
# import logging

# # Configure logging
# log_dir = Path(__file__).parent.parent / "logs"
# log_dir.mkdir(exist_ok=True)

# logging.basicConfig(
#     level=logging.DEBUG,
#     format='%(asctime)s - %(levelname)s - %(message)s',
#     handlers=[
#         logging.FileHandler(log_dir / "harvest_server.log"),
#         logging.FileHandler(log_dir / "harvest_pii.log"),
#         logging.StreamHandler()
#     ]
# )

# logger = logging.getLogger("harvest_server")

# Add root directory to Python path
script_dir = Path(__file__).parent        # .../Harvest/Src/
harvest_dir = script_dir.parent           # .../Harvest/
root_dir = harvest_dir.parent             # .../AIEnterpricePlatformPOC/
sys.path.append(str(root_dir))

# Now import PIIManager and other imports
from pii_manager import PIIManager
from dotenv import load_dotenv
from rbac_fastmcp import RBACFastMCP as FastMCP

# Get paths
script_dir = Path(__file__).parent        # .../Harvest/Src/
harvest_dir = script_dir.parent           # .../Harvest/
root_dir = harvest_dir.parent             # .../AIEnterpricePlatformPOC/
env_path = root_dir / '.env' 

# Load .env from parent directory
load_dotenv(dotenv_path=env_path)

# Debug: Print env file location
# print("=== DEBUG INFO ===")
# print(f"Script path: {__file__}")
# print(f"Looking for .env at: {env_path}")
# print(f"File exists: {env_path.exists()}")
# print(f"HARVEST_ACCOUNT_ID: {os.environ.get('HARVEST_ACCOUNT_ID')}")
# print(f"HARVEST_API_KEY: {'*' * len(os.environ.get('HARVEST_API_KEY', '')) if os.environ.get('HARVEST_API_KEY') else 'NOT FOUND'}")
# print("==================")


print("Starting server")

# Initialize FastMCP server
mcp = FastMCP("harvest-api", service="harvest")

# Initialize PII Manager for masking
pii_manager = PIIManager('harvest')

# Get environment variables for Harvest API
HARVEST_ACCOUNT_ID = os.environ.get("HARVEST_ACCOUNT_ID")
HARVEST_API_KEY = os.environ.get("HARVEST_API_KEY")

if not HARVEST_ACCOUNT_ID or not HARVEST_API_KEY:
    raise ValueError(
        "Missing Harvest API credentials. Set HARVEST_ACCOUNT_ID and HARVEST_API_KEY environment variables."
    )

print(f"FastMCP instance created: {mcp}")
print(f"FastMCP type: {type(mcp)}")

# Helper function to make Harvest API requests
# ...existing code...

# Helper function to make Harvest API requests with proper timeout
async def harvest_request(path, params=None, method="GET"):
    headers = {
        "Harvest-Account-Id": HARVEST_ACCOUNT_ID,
        "Authorization": f"Bearer {HARVEST_API_KEY}",
        "User-Agent": "Harvest MCP Server",
        "Content-Type": "application/json",
    }

    url = f"https://api.harvestapp.com/v2/{path}"

    # Configure timeout settings - 30 seconds total, 10 seconds for connection
    timeout = httpx.Timeout(30.0, connect=10.0)
    
    async with httpx.AsyncClient(timeout=timeout) as client:
        try:
            if method == "GET":
                response = await client.get(url, headers=headers, params=params)
            else:
                response = await client.request(method, url, headers=headers, json=params)

            if response.status_code != 200:
                raise Exception(
                    f"Harvest API Error: {response.status_code} {response.text}"
                )

            # Get the raw response
            raw_response = response.json()
            
            # Apply PII masking to the response with minimal logging
            try:
                masked_response = pii_manager.mask_response(raw_response)
                print(f"PII masking completed for {path}")
                return masked_response
            except Exception as e:
                print(f"Warning: PII masking failed for {path}: {str(e)}")
                return raw_response  # Return original response if masking fails
                
        except httpx.TimeoutException:
            raise Exception(f"Request to {path} timed out after 30 seconds")
        except Exception as e:
            raise Exception(f"Request to {path} failed: {str(e)}")

@mcp.tool()
async def list_users(is_active: bool = None, page: int = None, per_page: int = None):
    """List all users in your Harvest account.

    Args:
        is_active: Pass true to only return active users and false to return inactive users
        page: The page number for pagination
        per_page: The number of records to return per page (1-2000)
    """
    print(f"list_users called - tool registered successfully")
    params = {}
    if is_active is not None:
        params["is_active"] = "true" if is_active else "false"
    else:
        params["is_active"] = "true"
    if page is not None:
        params["page"] = str(page)
    if per_page is not None:
        params["per_page"] = str(per_page)
    else:
        params["per_page"] = 200

    response = await harvest_request("users", params)
    #logger.debug(f"Returned to User_list and response is - {response}")
    return json.dumps(response, indent=2)


@mcp.tool()
async def get_user_details(user_id: int):
    """Retrieve details for a specific user.

    Args:
        user_id: The ID of the user to retrieve
    """
    response = await harvest_request(f"users/{user_id}")
    return json.dumps(response, indent=2)


@mcp.tool()
async def list_time_entries(
    user_id: int = None,
    from_date: str = None,
    to_date: str = None,
    is_running: bool = None,
    is_billable: bool = None,
):
    """List time entries with optional filtering.

    Args:
        user_id: Filter by user ID
        from_date: Only return time entries with a spent_date on or after the given date (YYYY-MM-DD)
        to_date: Only return time entries with a spent_date on or before the given date (YYYY-MM-DD)
        is_running: Pass true to only return running time entries and false to return non-running time entries
        is_billable: Pass true to only return billable time entries and false to return non-billable time entries
    """
    params = {}
    if user_id is not None:
        params["user_id"] = str(user_id)
    if from_date is not None:
        params["from"] = from_date
    if to_date is not None:
        params["to"] = to_date
    if is_running is not None:
        params["is_running"] = "true" if is_running else "false"
    if is_billable is not None:
        params["is_billable"] = "true" if is_billable else "false"

    response = await harvest_request("time_entries", params)
    return json.dumps(response, indent=2)


@mcp.tool()
async def create_time_entry(
    project_id: int, task_id: int, spent_date: str, hours: float, notes: str = None
):
    """Create a new time entry.

    Args:
        project_id: The ID of the project to associate with the time entry
        task_id: The ID of the task to associate with the time entry
        spent_date: The date when the time was spent (YYYY-MM-DD)
        hours: The number of hours spent
        notes: Optional notes about the time entry
    """
    params = {
        "project_id": project_id,
        "task_id": task_id,
        "spent_date": spent_date,
        "hours": hours,
    }

    if notes:
        params["notes"] = notes

    response = await harvest_request("time_entries", params, method="POST")
    return json.dumps(response, indent=2)


@mcp.tool()
async def stop_timer(time_entry_id: int):
    """Stop a running timer.

    Args:
        time_entry_id: The ID of the running time entry to stop
    """
    response = await harvest_request(
        f"time_entries/{time_entry_id}/stop", method="PATCH"
    )
    return json.dumps(response, indent=2)


@mcp.tool()
async def start_timer(project_id: int, task_id: int, notes: str = None):
    """Start a new timer.

    Args:
        project_id: The ID of the project to associate with the time entry
        task_id: The ID of the task to associate with the time entry
        notes: Optional notes about the time entry
    """
    params = {
        "project_id": project_id,
        "task_id": task_id,
    }

    if notes:
        params["notes"] = notes

    response = await harvest_request("time_entries", params, method="POST")
    return json.dumps(response, indent=2)


@mcp.tool()
async def list_projects(client_id: int = None, is_active: bool = None):
    """List projects with optional filtering.

    Args:
        client_id: Filter by client ID
        is_active: Pass true to only return active projects and false to return inactive projects
    """
    params = {}
    if client_id is not None:
        params["client_id"] = str(client_id)
    if is_active is not None:
        params["is_active"] = "true" if is_active else "false"

    response = await harvest_request("projects", params)
    return json.dumps(response, indent=2)


@mcp.tool()
async def get_project_details(project_id: int):
    """Get detailed information about a specific project.

    Args:
        project_id: The ID of the project to retrieve
    """
    response = await harvest_request(f"projects/{project_id}")
    return json.dumps(response, indent=2)


@mcp.tool()
async def list_clients(is_active: bool = None):
    """List clients with optional filtering.

    Args:
        is_active: Pass true to only return active clients and false to return inactive clients
    """
    params = {}
    if is_active is not None:
        params["is_active"] = "true" if is_active else "false"

    response = await harvest_request("clients", params)
    return json.dumps(response, indent=2)


@mcp.tool()
async def get_client_details(client_id: int):
    """Get detailed information about a specific client.

    Args:
        client_id: The ID of the client to retrieve
    """
    response = await harvest_request(f"clients/{client_id}")
    return json.dumps(response, indent=2)


@mcp.tool()
async def list_tasks(is_active: bool = None):
    """List all tasks with optional filtering.

    Args:
        is_active: Pass true to only return active tasks and false to return inactive tasks
    """
    params = {}
    if is_active is not None:
        params["is_active"] = "true" if is_active else "false"

    response = await harvest_request("tasks", params)
    return json.dumps(response, indent=2)


@mcp.tool()
async def get_unsubmitted_timesheets(
    user_id: int = None,
    from_date: str = None,
    to_date: str = None,
    page: int = None,
    per_page: int = None,
):
    """Get unsubmitted timesheets (time entries that haven't been submitted for approval).

    This function queries for time entries that are not yet closed/submitted, which typically
    means they are still editable and haven't been submitted for approval or invoicing.

    Args:
        user_id: Filter by specific user ID (optional)
        from_date: Only return time entries with a spent_date on or after the given date (YYYY-MM-DD)
        to_date: Only return time entries with a spent_date on or before the given date (YYYY-MM-DD)
        page: The page number for pagination
        per_page: The number of records to return per page (1-2000)
    """
    params = {}
    if user_id is not None:
        params["user_id"] = str(user_id)
    if from_date is not None:
        params["from"] = from_date
    if to_date is not None:
        params["to"] = to_date
    if page is not None:
        params["page"] = str(page)
    if per_page is not None:
        params["per_page"] = str(per_page)
    else:
        params["per_page"] = "200"

    # Get all time entries first
    response = await harvest_request("time_entries", params)

    # Filter for unsubmitted entries (those that are not closed)
    unsubmitted_entries = []
    if "time_entries" in response:
        for entry in response["time_entries"]:
            # Time entries that are not closed are considered unsubmitted
            if not entry.get("is_closed", False):
                unsubmitted_entries.append(entry)

    # Create a response structure similar to the original API response
    filtered_response = {
        "time_entries": unsubmitted_entries,
        "per_page": response.get("per_page", len(unsubmitted_entries)),
        "total_pages": 1,  # Simplified since we're filtering client-side
        "total_entries": len(unsubmitted_entries),
        "next_page": None,
        "previous_page": None,
        "page": response.get("page", 1),
        "links": response.get("links", {})
    }

    return json.dumps(filtered_response, indent=2)

@mcp.tool()
async def list_invoices(
    client_id: int = None,
    project_id: int = None,
    updated_since: str = None,
    from_date: str = None,
    to_date: str = None,
    state: str = None,
    page: int = None,
    per_page: int = None,
):
    """List invoices with optional filtering.

    Args:
        client_id: Filter invoices by a specific client ID
        project_id: Filter invoices associated with a particular project ID
        updated_since: Retrieve invoices updated since a specific date and time (ISO 8601 format)
        from_date: Retrieve invoices issued on or after a specific date (YYYY-MM-DD)
        to_date: Retrieve invoices issued on or before a specific date (YYYY-MM-DD)
        state: Filter invoices by their state (draft, open, paid, or closed)
        page: The page number for pagination
        per_page: The number of records to return per page (1-2000)
    """
    params = {}
    if client_id is not None:
        params["client_id"] = str(client_id)
    if project_id is not None:
        params["project_id"] = str(project_id)
    if updated_since is not None:
        params["updated_since"] = updated_since
    if from_date is not None:
        params["from"] = from_date
    if to_date is not None:
        params["to"] = to_date
    if state is not None:
        if state.lower() in ["draft", "open", "paid", "closed"]:
            params["state"] = state.lower()
        else:
            raise ValueError("State must be one of: draft, open, paid, closed")
    if page is not None:
        params["page"] = str(page)
    if per_page is not None:
        params["per_page"] = str(per_page)
    else:
        params["per_page"] = "100"

    response = await harvest_request("invoices", params)
    return json.dumps(response, indent=2)


@mcp.tool()
async def get_invoice_details(invoice_id: int):
    """Get detailed information about a specific invoice.

    Args:
        invoice_id: The ID of the invoice to retrieve
    """
    response = await harvest_request(f"invoices/{invoice_id}")
    return json.dumps(response, indent=2)


@mcp.tool()
async def list_recent_invoices(days: int = 30, state: str = None):
    """List invoices from the last specified number of days.

    Args:
        days: Number of days back to retrieve invoices (default: 30)
        state: Filter by invoice state (draft, open, paid, closed)
    """
    from datetime import datetime, timedelta
    
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days)
    
    params = {
        "from": start_date.strftime('%Y-%m-%d'),
        "to": end_date.strftime('%Y-%m-%d'),
        "per_page": "200"
    }
    
    if state is not None:
        if state.lower() in ["draft", "open", "paid", "closed"]:
            params["state"] = state.lower()
        else:
            raise ValueError("State must be one of: draft, open, paid, closed")

    response = await harvest_request("invoices", params)
    return json.dumps(response, indent=2)


@mcp.tool()
async def list_unpaid_invoices():
    """List all unpaid invoices (invoices with state 'open').
    
    This is a convenience function to quickly see invoices that need payment.
    """
    params = {
        "state": "open",
        "per_page": "200"
    }

    response = await harvest_request("invoices", params)
    return json.dumps(response, indent=2)


@mcp.tool()
async def get_invoice_summary():
    """Get a summary of invoices by state for quick overview.
    
    Returns count and total amounts for each invoice state.
    """
    # Get all invoices for summary
    all_invoices_response = await harvest_request("invoices", {"per_page": "2000"})
    
    if "invoices" not in all_invoices_response:
        return json.dumps({"error": "No invoices found"}, indent=2)
    
    invoices = all_invoices_response["invoices"]
    
    summary = {
        "total_invoices": len(invoices),
        "by_state": {
            "draft": {"count": 0, "total_amount": 0},
            "open": {"count": 0, "total_amount": 0},
            "paid": {"count": 0, "total_amount": 0},
            "closed": {"count": 0, "total_amount": 0}
        },
        "total_outstanding": 0,
        "total_paid": 0
    }
    
    for invoice in invoices:
        state = invoice.get("state", "unknown")
        amount = float(invoice.get("amount", 0))
        due_amount = float(invoice.get("due_amount", 0))
        
        if state in summary["by_state"]:
            summary["by_state"][state]["count"] += 1
            summary["by_state"][state]["total_amount"] += amount
            
        if state == "open":
            summary["total_outstanding"] += due_amount
        elif state == "paid":
            summary["total_paid"] += amount
    
    return json.dumps(summary, indent=2)

# === FIXED PROMPTS ===
@mcp.prompt()
def harvest_assistant():
    """Guidance for choosing and calling Harvest tools from natural language requests"""
    return (
        "You are a Harvest assistant. Interpret the user's natural language, then choose the most appropriate Harvest tool "
        "and parameters. Prefer narrow queries and correct defaults.\n\n"
        "General rules:\n"
        "- Dates must be YYYY-MM-DD. If a range is implied (e.g., 'last week'), compute from today.\n"
        "- If listing, default is_active=true and per_page=200 unless the user asks otherwise.\n"
        "- For time entries, include from/to when a period is implied.\n"
        "- Never guess IDs; ask the user or list entities first.\n"
        "- Use start_timer to start work; use stop_timer with a specific time_entry_id to stop.\n\n"
        "Common flows:\n"
        "1) 'What did I work on last week?': call list_time_entries with from/to for last week.\n"
        "2) 'Start a timer for Project X / Task Y': if IDs unknown, list_projects (filter by name client-side) and list_tasks, then call start_timer.\n"
        "3) 'Show active projects/clients/tasks': use list_projects/list_clients/list_tasks with is_active=true.\n"
        "4) 'Create a time entry': call create_time_entry with project_id, task_id, spent_date, hours, and optional notes.\n\n"
        "See resource harvest://cheatsheet for parameters and examples."
    )


@mcp.prompt()
def log_hours_simple(input: str = ""):
    """Log hours from a natural language description like '2.5 hours on Design task for Project Alpha yesterday'"""
    return (
        f"Parse this time logging request and extract:\n"
        f"- Hours worked\n"
        f"- Project name\n" 
        f"- Task name\n"
        f"- Date (convert relative dates like 'yesterday' to YYYY-MM-DD)\n"
        f"- Notes (optional)\n\n"
        f"Request: {input}\n\n"
        f"Then use the harvest://projects_list and harvest://tasks_list resources to find the correct IDs "
        f"and call create_time_entry with the proper parameters."
    )


@mcp.prompt()
def show_week_timesheet(user_id: int = None):
    """Show timesheet entries for the current week"""
    today = datetime.today()
    start_of_week = today - timedelta(days=today.weekday())
    end_of_week = start_of_week + timedelta(days=6)
    
    return (
        f"Show timesheet for current week ({start_of_week.strftime('%Y-%m-%d')} to {end_of_week.strftime('%Y-%m-%d')}).\n"
        f"Call get_unsubmitted_timesheets with:\n"
        f"- from_date: {start_of_week.strftime('%Y-%m-%d')}\n"
        f"- to_date: {end_of_week.strftime('%Y-%m-%d')}\n"
        f"- user_id: {user_id if user_id else 'all users'}"
    )


@mcp.prompt()
def start_timer_simple(project_name: str = "", task_name: str = "", notes: str = ""):
    """Start a timer by giving project & task names instead of IDs"""
    return (
        f"Start a timer for:\n"
        f"- Project: {project_name}\n"
        f"- Task: {task_name}\n"
        f"- Notes: {notes}\n\n"
        f"Steps:\n"
        f"1. Use harvest://projects_list resource to find project ID for '{project_name}'\n"
        f"2. Use harvest://tasks_list resource to find task ID for '{task_name}'\n"
        f"3. Call start_timer with the found IDs and notes"
    )


# === FIXED RESOURCES ===
@mcp.resource("harvest://cheatsheet")
def harvest_cheatsheet():
    """Concise reference of available tools, parameters, and example prompts"""
    return (
        "# Harvest MCP Cheatsheet\n\n"
        "## Date tips\n"
        "- Format: YYYY-MM-DD (e.g., 2025-08-12)\n"
        "- Last week: from = Monday of last week, to = Sunday of last week\n"
        "- This month: from = first of this month, to = today\n\n"
        "## Tools\n"
        "- list_users(is_active: bool = true, page: int?, per_page: int=200)\n"
        "- get_user_details(user_id: int)\n"
        "- list_time_entries(user_id: int?, from_date: str?, to_date: str?, is_running: bool?, is_billable: bool?)\n"
        "- create_time_entry(project_id: int, task_id: int, spent_date: str, hours: float, notes: str?)\n"
        "- start_timer(project_id: int, task_id: int, notes: str?)\n"
        "- stop_timer(time_entry_id: int)\n"
        "- list_projects(client_id: int?, is_active: bool?)\n"
        "- get_project_details(project_id: int)\n"
        "- list_clients(is_active: bool?)\n"
        "- get_client_details(client_id: int)\n"
        "- list_tasks(is_active: bool?)\n"
        "- get_unsubmitted_timesheets(user_id: int?, from_date: str?, to_date: str?, page: int?, per_page: int?)\n\n"
        "- list_invoices(client_id: int?, project_id: int?, from_date: str?, to_date: str?, state: str?, page: int?, per_page: int?)\n"
        "- get_invoice_details(invoice_id: int)\n"
        "- list_recent_invoices(days: int=30, state: str?)\n"
        "- list_unpaid_invoices()\n"
        "- get_invoice_summary()\n"
        "## Example prompts\n"
        "- 'List my active projects' → list_projects(is_active=true)\n"
        "- 'Show time entries from last week' → list_time_entries(from='YYYY-MM-DD', to='YYYY-MM-DD')\n"
        "- 'Start a timer for project 123, task 456 with notes' → start_timer(123, 456, notes='...')\n"
        "- 'Create a 1.5h entry on 2025-08-10 for project 123 task 456' → create_time_entry(123, 456, '2025-08-10', 1.5)\n"
        "- 'Active clients' → list_clients(is_active=true)\n"
        "- 'Show all invoices' → list_invoices()\n"
        "- 'List unpaid invoices' → list_unpaid_invoices()\n"
        "- 'Show invoices from last week' → list_recent_invoices(days=7)\n"
        "- 'Get invoice summary' → get_invoice_summary()\n"
        "- 'Show paid invoices' → list_invoices(state='paid')\n"
    )


@mcp.resource("harvest://projects_list")
async def projects_list():
    """List of all active projects with their IDs and names"""
    try:
        data = await harvest_request("projects", {"is_active": "true"})
        return json.dumps(
            [{"id": p["id"], "name": p["name"]} for p in data.get("projects", [])],
            indent=2
        )
    except Exception as e:
        return json.dumps({"error": f"Failed to fetch projects: {str(e)}"})


@mcp.resource("harvest://tasks_list")
async def tasks_list():
    """List of all active tasks with their IDs and names"""
    try:
        data = await harvest_request("tasks", {"is_active": "true"})
        return json.dumps(
            [{"id": t["id"], "name": t["name"]} for t in data.get("tasks", [])],
            indent=2
        )
    except Exception as e:
        return json.dumps({"error": f"Failed to fetch tasks: {str(e)}"})


if __name__ == "__main__":
    # Running in HTTP mode to act as a network service
    print("Starting Harvest MCP Server in HTTP mode on port 8002...")
    mcp.run(transport="http", host="0.0.0.0", port=8002)