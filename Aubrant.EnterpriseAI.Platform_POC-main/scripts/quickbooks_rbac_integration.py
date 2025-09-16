# RBAC Integration for QuickBooks MCP Server
# Add these imports and modifications to your quickbooks_mcp_server.py

# Add this import after line 36 (after pii_manager import)
from rbac_manager import RBACManager

# Add this initialization after line 44 (after pii_manager initialization)
# Initialize RBAC Manager for access control
rbac_manager = RBACManager('quickbooks')

# Add this decorator function after line 52 (after FastMCP instance creation)
def require_qbo_access(query_pattern: str = None):
    """
    Decorator to enforce RBAC for QuickBooks tools and queries
    
    Args:
        query_pattern: Specific query pattern to check (for complex queries)
    """
    def decorator(func):
        async def wrapper(*args, **kwargs):
            # Get user role from environment or request context
            user_role = os.environ.get("USER_ROLE", "employee")
            
            # For quickbooks_query function, check the actual query being executed
            if func.__name__ == "quickbooks_query" and len(args) > 0:
                query = args[0]  # First argument is the query
                
                # Check if user can access this specific query
                has_access = check_query_access(user_role, query)
                
                if not has_access:
                    error_msg = (
                        f"Access Denied: Role '{user_role}' does not have permission to execute query: '{query}'. "
                        f"Allowed query patterns: {', '.join(rbac_manager.get_role_tools(user_role))}"
                    )
                    print(f"RBAC: Query access denied for role '{user_role}': {query}")
                    return json.dumps({
                        "error": "Access Denied",
                        "message": error_msg,
                        "role": user_role,
                        "query": query
                    }, indent=2)
            else:
                # For other tools, check tool-level access
                tool_name = query_pattern or func.__name__
                has_access, error_message = rbac_manager.check_and_enforce_access(user_role, tool_name)
                
                if not has_access:
                    print(f"RBAC: Tool access denied for role '{user_role}' to tool '{tool_name}'")
                    return json.dumps({
                        "error": "Access Denied", 
                        "message": error_message,
                        "role": user_role,
                        "tool": tool_name
                    }, indent=2)
            
            print(f"RBAC: Access granted for role '{user_role}'")
            return await func(*args, **kwargs)
        
        # Preserve function metadata
        wrapper.__name__ = func.__name__
        wrapper.__doc__ = func.__doc__
        return wrapper
    return decorator

def check_query_access(role: str, query: str) -> bool:
    """
    Check if a role has access to execute a specific QuickBooks query
    
    Args:
        role: User role
        query: SQL query string
        
    Returns:
        bool: True if access is granted
    """
    allowed_patterns = rbac_manager.get_role_tools(role)
    
    # Check for wildcard access
    if "*" in allowed_patterns:
        return True
    
    # Check for exact query match
    if query in allowed_patterns:
        return True
    
    # Check for tool-level access (e.g., "quickbooks_query")
    if "quickbooks_query" in allowed_patterns:
        return True
    
    # Check for pattern matching
    query_lower = query.lower().strip()
    
    for pattern in allowed_patterns:
        pattern_lower = pattern.lower().strip()
        
        # Direct pattern match
        if pattern_lower == query_lower:
            return True
        
        # Check if query matches allowed entity patterns
        if pattern_lower.startswith("select") and query_lower.startswith("select"):
            # Extract entity name from both pattern and query
            pattern_entity = extract_entity_from_query(pattern_lower)
            query_entity = extract_entity_from_query(query_lower)
            
            if pattern_entity and query_entity:
                # Allow if querying the same entity
                if pattern_entity == query_entity:
                    return True
                
                # Allow if pattern has wildcard for the entity
                if pattern_entity.endswith("*") and query_entity.startswith(pattern_entity[:-1]):
                    return True
    
    return False

def extract_entity_from_query(query: str) -> str:
    """Extract the main entity being queried from a SQL query"""
    try:
        # Simple regex to extract entity from "SELECT ... FROM Entity ..."
        import re
        match = re.search(r'from\s+(\w+)', query.lower())
        if match:
            return match.group(1)
    except:
        pass
    return ""

# Add these new RBAC-specific tools

@mcp.tool()
@require_qbo_access()
async def get_qbo_user_permissions(user_role: str = None):
    """Get permissions and access summary for a user role in QuickBooks.
    
    Args:
        user_role: The role to check (defaults to current user's role from environment)
    """
    if user_role is None:
        user_role = os.environ.get("USER_ROLE", "employee")
    
    summary = rbac_manager.get_access_summary(user_role)
    
    # Add QuickBooks-specific information
    summary["allowed_queries"] = rbac_manager.get_role_tools(user_role)
    summary["can_access_all_entities"] = "*" in rbac_manager.get_role_tools(user_role)
    
    return json.dumps(summary, indent=2)

@mcp.tool()
@require_qbo_access()
async def list_qbo_available_roles():
    """List all available roles in the QuickBooks RBAC system."""
    roles = rbac_manager.get_all_roles()
    return json.dumps({
        "available_roles": roles,
        "total_roles": len(roles),
        "current_user_role": os.environ.get("USER_ROLE", "employee")
    }, indent=2)

@mcp.tool()
@require_qbo_access()
async def get_allowed_queries(user_role: str = None):
    """Get list of queries/patterns allowed for the current user or specified role.
    
    Args:
        user_role: The role to check (defaults to current user's role from environment)
    """
    if user_role is None:
        user_role = os.environ.get("USER_ROLE", "employee")
    
    allowed_patterns = rbac_manager.get_role_tools(user_role)
    
    return json.dumps({
        "role": user_role,
        "allowed_query_patterns": allowed_patterns,
        "pattern_count": len(allowed_patterns),
        "has_wildcard_access": "*" in allowed_patterns,
        "can_use_quickbooks_query": "quickbooks_query" in allowed_patterns or "*" in allowed_patterns
    }, indent=2)

@mcp.tool()
@require_qbo_access()
async def validate_query_access(query: str, user_role: str = None):
    """Validate if a specific query is allowed for a role before execution.
    
    Args:
        query: The QuickBooks query to validate
        user_role: The role to check (defaults to current user's role from environment)
    """
    if user_role is None:
        user_role = os.environ.get("USER_ROLE", "employee")
    
    has_access = check_query_access(user_role, query)
    
    result = {
        "query": query,
        "role": user_role,
        "access_granted": has_access,
        "allowed_patterns": rbac_manager.get_role_tools(user_role)
    }
    
    if not has_access:
        result["reason"] = "Query does not match any allowed patterns for this role"
    
    return json.dumps(result, indent=2)

# Modify the original quickbooks_query function to include RBAC
# Original tool:
# @mcp.tool()
# async def quickbooks_query(query: str, minorversion: Optional[int] = None, use_get: bool = True):

# Modified with RBAC:
# @mcp.tool()
# @require_qbo_access()  # This will check query-level access
# async def quickbooks_query(query: str, minorversion: Optional[int] = None, use_get: bool = True):

# Utility function to get entity-specific access
def get_entity_access_summary(role: str) -> Dict[str, bool]:
    """Get summary of entity access for a role"""
    entities = ["Invoice", "Customer", "Payment", "Bill", "Purchase", "Account", "Item", "Vendor"]
    access_summary = {}
    
    for entity in entities:
        query = f"Select * from {entity}"
        access_summary[entity] = check_query_access(role, query)
    
    return access_summary

@mcp.tool()
@require_qbo_access()
async def get_entity_access_summary(user_role: str = None):
    """Get summary of which QuickBooks entities the role can access.
    
    Args:
        user_role: The role to check (defaults to current user's role from environment)
    """
    if user_role is None:
        user_role = os.environ.get("USER_ROLE", "employee")
    
    entity_access = get_entity_access_summary(user_role)
    
    return json.dumps({
        "role": user_role,
        "entity_access": entity_access,
        "accessible_entities": [entity for entity, access in entity_access.items() if access],
        "restricted_entities": [entity for entity, access in entity_access.items() if not access]
    }, indent=2)

# Environment variable setup instructions:
# Set USER_ROLE environment variable to test different roles:
# 
# For C-Suite access: set USER_ROLE=c_suite
# For Finance team: set USER_ROLE=finance
# For Management: set USER_ROLE=management  
# For Sales: set USER_ROLE=sales
# For Employee: set USER_ROLE=employee
# etc.

print("RBAC integration loaded for QuickBooks MCP server")
print(f"Available roles: {rbac_manager.get_all_roles()}")
print(f"Current user role: {os.environ.get('USER_ROLE', 'employee (default)')}")
