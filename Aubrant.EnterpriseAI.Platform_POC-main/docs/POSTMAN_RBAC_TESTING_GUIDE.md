# 🚀 **Postman RBAC Testing Guide**

## 🔐 **How RBAC Works with Postman Calls**

When you make any tool call from Postman to your Harvest or QuickBooks MCP servers, the RBAC system automatically intercepts and validates the request **before** it reaches the actual tool function.

### 📋 **Step-by-Step RBAC Flow**

```
Postman Request → RBAC Decorator → Role Check → Permission Validation → Tool Execution or Access Denied
```

#### **Detailed Flow:**

1. **🌐 Postman sends JSON-RPC request** to MCP server
2. **🛡️ RBAC decorator intercepts** the tool call
3. **👤 System reads USER_ROLE** environment variable
4. **✅ RBAC validates permissions** against access_config.yaml
5. **🎯 Decision made:**
   - ✅ **Access Granted** → Execute the tool function
   - ❌ **Access Denied** → Return error JSON with details

---

## 🎭 **Role-Based Testing Process**

### **Step 1: Set User Role**

Before starting your MCP server, set the user role:

```bash
# Windows Command Prompt
set USER_ROLE=management

# Windows PowerShell
$env:USER_ROLE = "management"

# Linux/Mac
export USER_ROLE=management
```

### **Step 2: Start MCP Server**

```bash
# Activate virtual environment
.\activate.ps1

# Start Harvest server
python Harvest\Src\harvest_mcp_server.py

# OR start QuickBooks server
python QuickBooks\Src\quickbooks_mcp_server.py
```

### **Step 3: Test with Postman**

Use the requests provided below to test different access levels.

---

## 📊 **Postman Request Examples**

### 🌾 **Harvest MCP Server Examples**

#### **1. Get User Permissions (Always Allowed)**
```json
POST http://localhost:3000/mcp
Content-Type: application/json

{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "tools/call",
  "params": {
    "name": "get_user_permissions"
  }
}
```

**Expected Response:**
```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "service": "harvest",
    "role": "management",
    "allowed_tools": ["list_time_entries", "create_time_entry", "list_invoices", ...],
    "has_wildcard_access": false,
    "tool_count": 12
  }
}
```

#### **2. List Time Entries (Most Roles)**
```json
POST http://localhost:3000/mcp
Content-Type: application/json

{
  "jsonrpc": "2.0",
  "id": 2,
  "method": "tools/call",
  "params": {
    "name": "list_time_entries"
  }
}
```

#### **3. List Invoices (Restricted - Finance/Management Only)**
```json
POST http://localhost:3000/mcp
Content-Type: application/json

{
  "jsonrpc": "2.0",
  "id": 3,
  "method": "tools/call",
  "params": {
    "name": "list_invoices"
  }
}
```

**Access Denied Response (if role = "employee"):**
```json
{
  "jsonrpc": "2.0",
  "id": 3,
  "result": {
    "error": "Access Denied",
    "message": "Access Denied: Role 'employee' does not have permission to use tool 'list_invoices' in Harvest service. Allowed tools: list_time_entries, create_time_entry, list_projects, list_tasks, start_timer, stop_timer",
    "role": "employee",
    "tool": "list_invoices"
  }
}
```

#### **4. List Users (Highly Restricted - C-Suite/Senior Management Only)**
```json
POST http://localhost:3000/mcp
Content-Type: application/json

{
  "jsonrpc": "2.0",
  "id": 4,
  "method": "tools/call",
  "params": {
    "name": "list_users"
  }
}
```

### 💰 **QuickBooks MCP Server Examples**

#### **1. Get QBO User Permissions**
```json
POST http://localhost:3001/mcp
Content-Type: application/json

{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "tools/call",
  "params": {
    "name": "get_qbo_user_permissions"
  }
}
```

#### **2. Query Invoices (Finance/Management)**
```json
POST http://localhost:3001/mcp
Content-Type: application/json

{
  "jsonrpc": "2.0",
  "id": 2,
  "method": "tools/call",
  "params": {
    "name": "quickbooks_query",
    "arguments": {
      "query": "Select * from Invoice"
    }
  }
}
```

#### **3. Query Customers (Sales/Finance)**
```json
POST http://localhost:3001/mcp
Content-Type: application/json

{
  "jsonrpc": "2.0",
  "id": 3,
  "method": "tools/call",
  "params": {
    "name": "quickbooks_query",
    "arguments": {
      "query": "Select * from Customer"
    }
  }
}
```

#### **4. Validate Query Access**
```json
POST http://localhost:3001/mcp
Content-Type: application/json

{
  "jsonrpc": "2.0",
  "id": 4,
  "method": "tools/call",
  "params": {
    "name": "validate_query_access",
    "arguments": {
      "query": "Select * from Account"
    }
  }
}
```

---

## 🧪 **Testing Different Roles**

### **Test Scenario 1: Employee Role**

```bash
set USER_ROLE=employee
# Restart MCP server
```

**Expected Access:**
- ✅ `list_time_entries` - Allowed
- ✅ `create_time_entry` - Allowed
- ✅ `start_timer`, `stop_timer` - Allowed
- ❌ `list_invoices` - **Denied**
- ❌ `list_users` - **Denied**

### **Test Scenario 2: Management Role**

```bash
set USER_ROLE=management
# Restart MCP server
```

**Expected Access:**
- ✅ `list_time_entries` - Allowed
- ✅ `list_invoices` - Allowed
- ✅ `list_projects` - Allowed
- ❌ `list_users` - **Denied** (HR/Senior Management only)

### **Test Scenario 3: Finance Role**

```bash
set USER_ROLE=finance
# Restart MCP server
```

**Expected Access:**
- ✅ `list_invoices` - Allowed
- ✅ `get_invoice_summary` - Allowed
- ✅ `list_unpaid_invoices` - Allowed
- ✅ QuickBooks invoice queries - Allowed
- ❌ `list_users` - **Denied**

### **Test Scenario 4: C-Suite Role**

```bash
set USER_ROLE=c_suite
# Restart MCP server
```

**Expected Access:**
- ✅ **ALL TOOLS** - Full wildcard access (`*`)

---

## 🔍 **Understanding RBAC Responses**

### **✅ Successful Access**
When access is granted, you get the normal tool response:
```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    // Normal tool response data
    "time_entries": [...],
    "per_page": 200,
    "total_entries": 45
  }
}
```

### **❌ Access Denied**
When access is denied, you get an error response:
```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "error": "Access Denied",
    "message": "Access Denied: Role 'employee' does not have permission to use tool 'list_invoices' in Harvest service. Allowed tools: list_time_entries, create_time_entry, list_projects, list_tasks, start_timer, stop_timer",
    "role": "employee",
    "tool": "list_invoices"
  }
}
```

---

## 📋 **Quick Testing Checklist**

### **Before Testing:**
- [ ] Set `USER_ROLE` environment variable
- [ ] Restart MCP server to pick up new role
- [ ] Verify server is running and accessible

### **Test Each Role:**
- [ ] **Employee** - Basic access only
- [ ] **Management** - Project oversight access
- [ ] **Finance** - Invoice and financial access
- [ ] **C-Suite** - Full access to everything

### **Test Key Scenarios:**
- [ ] Allowed tool calls return data
- [ ] Denied tool calls return error messages
- [ ] Role switching works correctly
- [ ] Error messages are clear and helpful

---

## 🚨 **Troubleshooting**

### **Issue: All requests denied**
**Solution:** Check if `USER_ROLE` is set correctly:
```bash
echo %USER_ROLE%    # Windows CMD
echo $env:USER_ROLE # PowerShell
```

### **Issue: Role not found**
**Solution:** Verify role exists in access_config.yaml:
```bash
python -c "from rbac_manager import RBACManager; print(RBACManager('harvest').get_all_roles())"
```

### **Issue: Server not picking up role changes**
**Solution:** Restart the MCP server after changing `USER_ROLE`

### **Issue: RBAC not working**
**Solution:** Ensure RBAC integration code is added to your MCP servers

---

## 🎯 **Production Considerations**

In production, instead of using environment variables, you would:

1. **JWT Tokens** - Extract role from JWT token in request headers
2. **Database Lookup** - Query user role from database
3. **Session Management** - Store role in user session
4. **API Keys** - Associate roles with API keys

**Example Production Integration:**
```python
def get_user_role_from_token(request):
    token = request.headers.get('Authorization')
    decoded = jwt.decode(token, secret_key)
    return decoded.get('role', 'employee')

@require_role_access()
async def list_invoices():
    # Role is automatically extracted from JWT token
    pass
```

---

## 🎉 **Summary**

The RBAC system provides **enterprise-grade access control** for your MCP servers:

- 🔐 **Automatic validation** of every Postman request
- 🎭 **Role-based permissions** with fine-grained control
- 📋 **Clear error messages** for denied access
- 🧪 **Easy testing** with environment variable role switching
- 🏢 **Production-ready** architecture

**Test the system now with the provided Postman requests to see RBAC in action!**
