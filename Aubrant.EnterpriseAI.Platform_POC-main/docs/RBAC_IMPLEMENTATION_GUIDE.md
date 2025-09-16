# 🔐 RBAC Implementation Guide for AI Enterprise Platform

## Overview

This guide explains how to implement and use the Role-Based Access Control (RBAC) system for Harvest and QuickBooks MCP servers in the AI Enterprise Platform.

## 📁 File Structure

```
AIEnterpricePlatformPOC/
├── rbac_manager.py                    # Main RBAC manager
├── rbac_test_script.py               # Test suite
├── harvest_rbac_integration.py       # Harvest integration code
├── quickbooks_rbac_integration.py    # QuickBooks integration code
├── Harvest/
│   └── Config/
│       └── access_config.yaml        # Harvest role permissions
└── QuickBooks/
    └── Config/
        └── access_config.yaml        # QuickBooks role permissions
```

## 🚀 Quick Start

### 1. Install Dependencies

The RBAC system uses the existing project dependencies. Ensure your virtual environment is activated:

```bash
.\activate.ps1  # or activate.bat
```

### 2. Test the RBAC System

```bash
python rbac_test_script.py
```

### 3. Set User Role

Set the `USER_ROLE` environment variable to test different access levels:

```bash
# Windows
set USER_ROLE=management

# PowerShell
$env:USER_ROLE = "management"

# Linux/Mac
export USER_ROLE=management
```

## 🎭 Available Roles

### Harvest Roles

| Role | Description | Access Level |
|------|-------------|--------------|
| `c_suite` | Executive level | Full access (`*`) |
| `senior_management` | Senior leadership | Comprehensive oversight |
| `management` | Middle management | Project & team oversight |
| `project_manager` | Project managers | Project-focused access |
| `team_lead` | Team leaders | Limited oversight |
| `employee` | Standard employees | Basic time tracking |
| `contractor` | External workers | Minimal access |
| `finance` | Finance team | Invoice & billing focus |
| `hr` | HR team | User & time management |

### QuickBooks Roles

| Role | Description | Access Level |
|------|-------------|--------------|
| `c_suite` | Executive level | Full access (`*`) |
| `senior_management` | Senior leadership | Comprehensive financial data |
| `management` | Middle management | Operational financial access |
| `finance` | Finance team | Full financial analysis |
| `accounting` | Accounting team | Core accounting functions |
| `sales` | Sales team | Customer & invoice focus |
| `project_manager` | Project managers | Client & invoice access |
| `employee` | Standard employees | Limited operational access |
| `contractor` | External workers | Minimal access |
| `auditor` | Auditors | Read-only comprehensive |
| `analyst` | Business analysts | Reporting & analysis |

## 🔧 Integration Steps

### Step 1: Integrate Harvest MCP Server

Add these modifications to `Harvest/Src/harvest_mcp_server.py`:

1. **Add import** (after line 32):
```python
from rbac_manager import RBACManager
```

2. **Initialize RBAC** (after line 61):
```python
# Initialize RBAC Manager for access control
rbac_manager = RBACManager('harvest')
```

3. **Add decorator function** (after line 73):
```python
def require_role_access(tool_name: str = None):
    """Decorator to enforce RBAC for Harvest tools"""
    def decorator(func):
        async def wrapper(*args, **kwargs):
            actual_tool_name = tool_name or func.__name__
            user_role = os.environ.get("USER_ROLE", "employee")
            
            has_access, error_message = rbac_manager.check_and_enforce_access(user_role, actual_tool_name)
            
            if not has_access:
                return json.dumps({
                    "error": "Access Denied",
                    "message": error_message,
                    "role": user_role,
                    "tool": actual_tool_name
                }, indent=2)
            
            return await func(*args, **kwargs)
        
        wrapper.__name__ = func.__name__
        wrapper.__doc__ = func.__doc__
        return wrapper
    return decorator
```

4. **Add RBAC decorator to tools**:
```python
@mcp.tool()
@require_role_access()  # Add this line
async def list_users(is_active: bool = None, page: int = None, per_page: int = None):
    # ... existing function code
```

5. **Add RBAC management tools** (copy from `harvest_rbac_integration.py`)

### Step 2: Integrate QuickBooks MCP Server

Add these modifications to `QuickBooks/Src/quickbooks_mcp_server.py`:

1. **Add import** (after line 36):
```python
from rbac_manager import RBACManager
```

2. **Initialize RBAC** (after line 44):
```python
# Initialize RBAC Manager for access control
rbac_manager = RBACManager('quickbooks')
```

3. **Add decorator function** (copy from `quickbooks_rbac_integration.py`)

4. **Modify quickbooks_query tool**:
```python
@mcp.tool()
@require_qbo_access()  # Add this line
async def quickbooks_query(query: str, minorversion: Optional[int] = None, use_get: bool = True):
    # ... existing function code
```

## 🧪 Testing Access Control

### Test Different Roles

```bash
# Test as C-Suite (full access)
set USER_ROLE=c_suite
python Harvest\Src\harvest_mcp_server.py

# Test as Employee (limited access)
set USER_ROLE=employee
python Harvest\Src\harvest_mcp_server.py

# Test as Finance (invoice access)
set USER_ROLE=finance
python QuickBooks\Src\quickbooks_mcp_server.py
```

### Test with Postman

1. **Get user permissions**:
```json
{
  "method": "tools/call",
  "params": {
    "name": "get_user_permissions"
  }
}
```

2. **List available tools**:
```json
{
  "method": "tools/call", 
  "params": {
    "name": "get_available_tools"
  }
}
```

3. **Test denied access** (as employee trying to access invoices):
```json
{
  "method": "tools/call",
  "params": {
    "name": "list_invoices"
  }
}
```

## 🛡️ Security Features

### Access Control Levels

1. **Tool-level access**: Control which tools users can access
2. **Query-level access**: Control which QuickBooks queries users can execute
3. **Wildcard access**: `*` grants full access to all tools
4. **Pattern matching**: Support for pattern-based permissions

### Access Validation

- **Real-time validation**: Every tool call is validated
- **Detailed error messages**: Clear explanation of access denials
- **Audit logging**: Track access attempts and denials
- **Role validation**: Verify roles exist before granting access

## 📊 Monitoring and Auditing

### Log Analysis

The RBAC system logs all access attempts:

```
RBAC: Access granted for role 'management' to tool 'list_projects'
RBAC: Access denied for role 'employee' to tool 'list_invoices'
```

### Access Reports

Use the built-in tools to generate access reports:

```python
# Get comprehensive access summary
rbac_manager.get_access_summary('management')

# Get cross-service summary
multi_rbac.get_cross_service_summary('finance')
```

## 🔄 Configuration Management

### Adding New Roles

1. **Update access_config.yaml**:
```yaml
roles:
  new_role:
    harvest_tools:
      - list_projects
      - create_time_entry
    description: "Description of the new role"
```

2. **Restart the server** to load new configuration

### Modifying Permissions

1. **Edit the appropriate access_config.yaml file**
2. **Restart the affected MCP server**
3. **Test the changes** using the test script

### Tool Categories

Both access configs include tool categories for easier management:

```yaml
tool_categories:
  time_tracking:
    - list_time_entries
    - create_time_entry
  invoice_management:
    - list_invoices
    - get_invoice_details
```

## 🚨 Troubleshooting

### Common Issues

1. **"Invalid role" error**:
   - Check if role exists in access_config.yaml
   - Verify spelling and case sensitivity

2. **"Access Denied" for expected permissions**:
   - Check USER_ROLE environment variable
   - Verify tool name matches configuration

3. **RBAC manager not loading**:
   - Check file paths and imports
   - Verify access_config.yaml syntax

### Debug Mode

Enable debug logging in the RBAC manager:

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

## 🎯 Production Deployment

### Security Considerations

1. **Token-based authentication**: Replace environment variable with JWT tokens
2. **Database integration**: Store roles in database instead of YAML
3. **Audit trail**: Implement comprehensive audit logging
4. **Rate limiting**: Add rate limiting for security

### Performance Optimization

1. **Role caching**: Cache role permissions in memory
2. **Batch validation**: Validate multiple tools at once
3. **Lazy loading**: Load configurations only when needed

### Monitoring

1. **Access metrics**: Track access patterns and denials
2. **Performance monitoring**: Monitor RBAC overhead
3. **Security alerts**: Alert on suspicious access patterns

## 📋 API Reference

### RBACManager Methods

```python
# Validate role
rbac_manager.validate_role(role: str) -> bool

# Check tool access
rbac_manager.can_access_tool(role: str, tool_name: str) -> bool

# Get role tools
rbac_manager.get_role_tools(role: str) -> List[str]

# Get access summary
rbac_manager.get_access_summary(role: str) -> Dict[str, Any]

# Check and enforce access
rbac_manager.check_and_enforce_access(role: str, tool_name: str) -> tuple[bool, Optional[str]]
```

### Convenience Functions

```python
# Get RBAC manager for service
get_rbac_manager(service: str) -> Optional[RBACManager]

# Check tool access across services
check_tool_access(service: str, role: str, tool_name: str) -> tuple[bool, Optional[str]]
```

## 🎉 Conclusion

The RBAC system provides comprehensive access control for your AI Enterprise Platform, ensuring that users only have access to the tools and data appropriate for their role. The system is flexible, secure, and easy to configure and maintain.

For additional support or questions, refer to the test scripts and integration examples provided.
