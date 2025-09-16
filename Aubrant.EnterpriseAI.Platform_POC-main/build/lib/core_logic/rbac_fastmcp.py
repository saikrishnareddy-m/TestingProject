import os
import json
import functools

from mcp.server.fastmcp import FastMCP
from .rbac_manager import RBACManager

class RBACFastMCP(FastMCP):
    """
    FastMCP with built-in RBAC enforcement.
    This version reads the user role from an HTTP header if available,
    falling back to an environment variable.
    """
    
    def __init__(self, name: str, service: str, **kwargs):
        super().__init__(name, **kwargs)
        self.service = service
        self.rbac_manager = RBACManager(service)
    
    def _get_user_role(self, func_kwargs: dict) -> str:
        """Helper to extract user role from request headers or fallback to env var."""
        # Default role
        default_role = "employee"
        
        # Try to get the request object from the keyword arguments.
        # Frameworks like FastAPI often inject it this way.
        request = func_kwargs.get("request")
        
        if request and hasattr(request, "headers"):
            # If we have a request object with headers, use it.
            return request.headers.get("X-User-Role", default_role)
        else:
            # Otherwise, fall back to the environment variable for compatibility.
            return os.environ.get("USER_ROLE", default_role)

    def tool(self, *args, **kwargs):
        """Override tool decorator to add automatic RBAC."""
        def decorator(func):
            @functools.wraps(func)
            async def rbac_wrapper(*func_args, **func_kwargs):
                user_role = self._get_user_role(func_kwargs)
                tool_name = func.__name__
                
                # Special handling for QuickBooks query
                if tool_name == "quickbooks_query" and self.service == "quickbooks" and len(func_args) > 0:
                    query = func_args[0]
                    has_access = self._check_query_access(user_role, query)
                    
                    if not has_access:
                        return json.dumps({
                            "error": "Access Denied",
                            "message": f"Role '{user_role}' cannot execute query: '{query}'",
                            "role": user_role,
                            "service": self.service,
                            "allowed_patterns": self.rbac_manager.get_role_tools(user_role)
                        }, indent=2)
                else:
                    # Standard tool access check
                    has_access, error_message = self.rbac_manager.check_and_enforce_access(user_role, tool_name)
                    
                    if not has_access:
                        print(f"RBAC DENIED: Role '{user_role}' cannot access '{tool_name}'")
                        return json.dumps({
                            "error": "Access Denied",
                            "message": error_message,
                            "role": user_role,
                            "tool": tool_name,
                            "service": self.service
                        }, indent=2)
                
                # Access granted - execute original function
                print(f"RBAC GRANTED: Role '{user_role}' accessing '{tool_name}'")
                return await func(*func_args, **func_kwargs)
            
            return super(RBACFastMCP, self).tool(*args, **kwargs)(rbac_wrapper)
        
        return decorator
    
    def _check_query_access(self, role: str, query: str) -> bool:
        """Check QuickBooks query access"""
        allowed_patterns = self.rbac_manager.get_role_tools(role)
        
        if "*" in allowed_patterns or "quickbooks_query" in allowed_patterns or query in allowed_patterns:
            return True
        
        return False
    
    def prompt(self, *args, **kwargs):
        """Override prompt decorator to add automatic RBAC."""
        def decorator(func):
            @functools.wraps(func)
            def rbac_wrapper(*func_args, **func_kwargs):
                user_role = self._get_user_role(func_kwargs)
                prompt_name = func.__name__
                
                has_access, error_message = self.rbac_manager.check_and_enforce_access(user_role, prompt_name)
                
                if not has_access:
                    return f"Access Denied: {error_message}"
                
                return func(*func_args, **func_kwargs)
            
            return super(RBACFastMCP, self).prompt(*args, **kwargs)(rbac_wrapper)
        return decorator
    
    def resource(self, *args, **kwargs):
        """Override resource decorator to add automatic RBAC."""
        def decorator(func):
            @functools.wraps(func)
            def rbac_wrapper(*func_args, **func_kwargs):
                user_role = self._get_user_role(func_kwargs)
                resource_name = func.__name__
                
                has_access, error_message = self.rbac_manager.check_and_enforce_access(user_role, resource_name)
                
                if not has_access:
                    return f"Access Denied: {error_message}"
                
                return func(*func_args, **func_kwargs)
            
            return super(RBACFastMCP, self).resource(*args, **kwargs)(rbac_wrapper)
        return decorator