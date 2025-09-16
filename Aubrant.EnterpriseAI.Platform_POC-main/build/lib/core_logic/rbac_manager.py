"""
Role-Based Access Control (RBAC) Manager for AI Enterprise Platform
Handles user roles, permissions, and access control decisions for MCP servers.
This version is updated to read from a central configuration file.
"""

import yaml
import logging
from typing import Dict, List, Any, Optional
from pathlib import Path

logger = logging.getLogger(__name__)

class RBACManager:
    """
    Manages role-based access control for a specific MCP service by reading
    from a central configuration file.
    """
    
    _config = None
    _config_path = Path(__file__).parent / 'config_db' / 'rbac.yaml'

    @classmethod
    def _load_central_config(cls) -> Dict:
        """Load the central RBAC configuration from the YAML file."""
        if cls._config is not None:
            return cls._config

        try:
            if not cls._config_path.exists():
                logger.error(f"Central RBAC config file not found: {cls._config_path}")
                cls._config = {}
                return cls._config

            with open(cls._config_path, 'r') as file:
                cls._config = yaml.safe_load(file)
                logger.info(f"Loaded central RBAC config from {cls._config_path}")
                return cls._config if cls._config else {}
        except yaml.YAMLError as e:
            logger.error(f"Error parsing central RBAC YAML: {e}")
            cls._config = {}
            return cls._config

    def __init__(self, service: str):
        """
        Initialize RBAC Manager for a specific service.
        
        Args:
            service: Service name (e.g., 'harvest' or 'quickbooks')
        """
        self.service = service.lower()
        self.roles_config = self._load_central_config()
        self.valid_roles = set(self.roles_config.keys())
        
        logger.info(f"RBAC Manager initialized for service '{self.service}' with {len(self.valid_roles)} roles.")

    def get_role_tools(self, role: str) -> List[str]:
        """Get all tools accessible to a role for the specific service."""
        if role not in self.valid_roles:
            logger.warning(f"Invalid role requested: {role}")
            return []
        
        # Navigate the central config: roles -> role_name -> service_name -> tools_list
        role_permissions = self.roles_config.get(role, {})
        service_tools = role_permissions.get(self.service, [])
        
        return service_tools if isinstance(service_tools, list) else []

    def can_access_tool(self, role: str, tool_name: str) -> bool:
        """Check if a role can access a specific tool."""
        if role not in self.valid_roles:
            return False
        
        allowed_tools = self.get_role_tools(role)
        
        # Check for wildcard access
        if "*" in allowed_tools:
            return True
        
        # Check for exact tool name match
        if tool_name in allowed_tools:
            return True
        
        # Check for pattern matches (e.g., get_* matches get_invoices)
        for allowed_tool in allowed_tools:
            if allowed_tool.endswith("*") and tool_name.startswith(allowed_tool[:-1]):
                return True
        
        return False

    def get_denied_access_message(self, role: str, tool_name: str) -> str:
        """Get a formatted message for denied access."""
        allowed = self.get_role_tools(role)
        return (
            f"Access Denied: Role '{role}' does not have permission to use tool '{tool_name}' "
            f"in the '{self.service}' service. Allowed tools: {allowed}"
        )

    def check_and_enforce_access(self, role: str, tool_name: str) -> tuple[bool, Optional[str]]:
        """
        Check access and return result with an optional error message.
        
        Returns:
            tuple: (has_access: bool, error_message: Optional[str])
        """
        if role not in self.valid_roles:
            return False, f"Invalid role: '{role}'. Valid roles are: {list(self.valid_roles)}"
        
        if self.can_access_tool(role, tool_name):
            return True, None
        else:
            return False, self.get_denied_access_message(role, tool_name)


if __name__ == "__main__":
    # Test the refactored RBAC manager
    logging.basicConfig(level=logging.INFO)
    
    print("=== Testing Centralized RBAC Manager ===")
    
    # Test Harvest RBAC
    harvest_rbac = RBACManager('harvest')
    print(f"\n--- Harvest Service ---")
    print(f"Finance tools for Harvest: {harvest_rbac.get_role_tools('finance')}")
    print(f"Employee can access list_invoices: {harvest_rbac.can_access_tool('employee', 'list_invoices')}")
    print(f"Admin can access anything: {harvest_rbac.can_access_tool('admin', 'a_random_tool')}")
    
    # Test QuickBooks RBAC  
    qb_rbac = RBACManager('quickbooks')
    print(f"\n--- QuickBooks Service ---")
    print(f"Finance tools for QuickBooks: {qb_rbac.get_role_tools('finance')}")
    print(f"Employee tools for QuickBooks: {qb_rbac.get_role_tools('employee')}")
    has_access, msg = qb_rbac.check_and_enforce_access('employee', 'quickbooks_query')
    print(f"Employee check for quickbooks_query: {has_access}, {msg}")