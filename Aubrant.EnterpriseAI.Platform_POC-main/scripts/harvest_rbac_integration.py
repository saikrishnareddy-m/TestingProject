# RBAC Integration for Harvest MCP Server
# Add these imports and modifications to your harvest_mcp_server.py

# Add this import after line 32 (after pii_manager import)
from rbac_manager import RBACManager

# Add this initialization after line 61 (after pii_manager initialization)
# Initialize RBAC Manager for access control
rbac_manager = RBACManager('harvest')

# Add this decorator function after line 73 (after FastMCP instance creation)
def require_role_access(tool_name: str = None):
    """
    Decorator to enforce RBAC for Harvest tools
    
    Args:
        tool_name: Override the tool name (defaults to function name)
    """
    def decorator(func):
        async def wrapper(*args, **kwargs):
            # Get the actual tool name
            actual_tool_name = tool_name or func.__name__
            
            # Get user role from environment or request context
            # In production, this would come from JWT token or session
            user_role = os.environ.get("USER_ROLE", "employee")
            
            # Check access
            has_access, error_message = rbac_manager.check_and_enforce_access(user_role, actual_tool_name)
            
            if not has_access:
                print(f"RBAC: Access denied for role '{user_role}' to tool '{actual_tool_name}'")
                return json.dumps({
                    "error": "Access Denied",
                    "message": error_message,
                    "role": user_role,
                    "tool": actual_tool_name
                }, indent=2)
            
            print(f"RBAC: Access granted for role '{user_role}' to tool '{actual_tool_name}'")
            return await func(*args, **kwargs)
        
        # Preserve function metadata
        wrapper.__name__ = func.__name__
        wrapper.__doc__ = func.__doc__
        return wrapper
    return decorator

# Add this tool for role management
@mcp.tool()
async def get_user_permissions(user_role: str = None):
    """Get permissions and access summary for a user role.
    
    Args:
        user_role: The role to check (defaults to current user's role from environment)
    """
    if user_role is None:
        user_role = os.environ.get("USER_ROLE", "employee")
    
    summary = rbac_manager.get_access_summary(user_role)
    return json.dumps(summary, indent=2)

@mcp.tool()
async def list_available_roles():
    """List all available roles in the Harvest RBAC system."""
    roles = rbac_manager.get_all_roles()
    return json.dumps({
        "available_roles": roles,
        "total_roles": len(roles),
        "current_user_role": os.environ.get("USER_ROLE", "employee")
    }, indent=2)

# Example of how to modify existing tools - add @require_role_access() decorator:

# Original tool:
# @mcp.tool()
# async def list_users(is_active: bool = None, page: int = None, per_page: int = None):

# Modified with RBAC:
# @mcp.tool()
# @require_role_access()  # This will check if user can access 'list_users'
# async def list_users(is_active: bool = None, page: int = None, per_page: int = None):

# For tools with different names, specify the tool name:
# @mcp.tool()
# @require_role_access("get_invoices")  # Check access to 'get_invoices' instead of function name
# async def list_invoices(...):

# RBAC-aware tool filtering function
def get_available_tools_for_role(role: str = None) -> List[str]:
    """Get list of tools available to a specific role"""
    if role is None:
        role = os.environ.get("USER_ROLE", "employee")
    
    # List of all available tools in the server
    all_tools = [
        "list_users", "get_user_details", "list_time_entries", "create_time_entry",
        "stop_timer", "start_timer", "list_projects", "get_project_details", 
        "list_clients", "get_client_details", "list_tasks", "get_unsubmitted_timesheets",
        "list_invoices", "get_invoice_details", "list_recent_invoices", 
        "list_unpaid_invoices", "get_invoice_summary", "get_user_permissions",
        "list_available_roles"
    ]
    
    return rbac_manager.filter_tools(role, all_tools)

# Add this tool to expose available tools based on role
@mcp.tool()
async def get_available_tools(user_role: str = None):
    """Get list of tools available to the current user or specified role.
    
    Args:
        user_role: The role to check (defaults to current user's role from environment)
    """
    if user_role is None:
        user_role = os.environ.get("USER_ROLE", "employee")
    
    available_tools = get_available_tools_for_role(user_role)
    
    return json.dumps({
        "role": user_role,
        "available_tools": available_tools,
        "tool_count": len(available_tools),
        "has_wildcard_access": "*" in rbac_manager.get_role_tools(user_role)
    }, indent=2)

# Environment variable setup instructions:
# Set USER_ROLE environment variable to test different roles:
# 
# For C-Suite access: set USER_ROLE=c_suite
# For Management: set USER_ROLE=management  
# For Employee: set USER_ROLE=employee
# For Finance: set USER_ROLE=finance
# etc.

print("RBAC integration loaded for Harvest MCP server")
print(f"Available roles: {rbac_manager.get_all_roles()}")
print(f"Current user role: {os.environ.get('USER_ROLE', 'employee (default)')}")
