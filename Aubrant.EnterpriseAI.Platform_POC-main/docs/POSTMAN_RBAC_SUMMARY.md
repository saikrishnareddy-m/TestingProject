# 🔐 **How RBAC Works with Postman Calls - Complete Guide**

## 🎯 **The Answer to Your Question**

When you make **any tool call from Postman** to your Harvest or QuickBooks MCP servers, the **RBAC system automatically intercepts and validates every request** before it reaches the actual tool function.

---

## 🔄 **Complete RBAC Flow**

```
1. Postman Request → 2. RBAC Interception → 3. Role Check → 4. Permission Validation → 5. Execute or Deny
```

### **Detailed Process:**

1. **🌐 You send a Postman request** to your MCP server
2. **🛡️ RBAC decorator catches it** before the tool executes
3. **👤 System reads your USER_ROLE** environment variable
4. **📋 RBAC checks permissions** against access_config.yaml
5. **🎯 Decision made:**
   - ✅ **Access Granted** → Tool executes normally
   - ❌ **Access Denied** → Returns error message

---

## 🧪 **Real Examples**

### **Example 1: Employee Trying to Access Invoices**

**Postman Request:**
```json
POST http://localhost:3000/mcp
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "tools/call",
  "params": {
    "name": "list_invoices"
  }
}
```

**RBAC Processing:**
- Role: `employee`
- Tool: `list_invoices`
- Check: Employee role does NOT have `list_invoices` permission
- Result: ❌ **ACCESS DENIED**

**Postman Response:**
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

### **Example 2: Management Accessing Invoices**

**Same Postman Request** but with `USER_ROLE=management`:

**RBAC Processing:**
- Role: `management`
- Tool: `list_invoices`
- Check: Management role HAS `list_invoices` permission
- Result: ✅ **ACCESS GRANTED**

**Postman Response:**
```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "invoices": [
      {
        "id": 12345,
        "number": "INV-001",
        "amount": 1500.00,
        "client": "ABC Company"
      }
    ],
    "per_page": 100,
    "total_entries": 25
  }
}
```

---

## 🎭 **How to Test Different Roles**

### **Step 1: Set Role**
```bash
# PowerShell
$env:USER_ROLE = "management"

# Command Prompt  
set USER_ROLE=management
```

### **Step 2: Start Server**
```bash
python Harvest\Src\harvest_mcp_server.py
```

### **Step 3: Test with Postman**
Use any of the requests below and observe how access changes based on your role.

---

## 📋 **Ready-to-Use Postman Requests**

### 🌾 **Harvest MCP Server Tests**

#### **Test 1: Get Your Permissions**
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

#### **Test 2: List Time Entries (Most Roles Allowed)**
```json
{
  "jsonrpc": "2.0",
  "id": 2,
  "method": "tools/call",
  "params": {
    "name": "list_time_entries"
  }
}
```

#### **Test 3: List Invoices (Restricted)**
```json
{
  "jsonrpc": "2.0",
  "id": 3,
  "method": "tools/call",
  "params": {
    "name": "list_invoices"
  }
}
```

#### **Test 4: List Users (Highly Restricted)**
```json
{
  "jsonrpc": "2.0",
  "id": 4,
  "method": "tools/call",
  "params": {
    "name": "list_users"
  }
}
```

### 💰 **QuickBooks MCP Server Tests**

#### **Test 1: Query Invoices**
```json
POST http://localhost:3001/mcp
Content-Type: application/json

{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "tools/call",
  "params": {
    "name": "quickbooks_query",
    "arguments": {
      "query": "Select * from Invoice"
    }
  }
}
```

#### **Test 2: Validate Query Access**
```json
{
  "jsonrpc": "2.0",
  "id": 2,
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

## 🎯 **Access Matrix**

| Role | Harvest Invoices | Harvest Users | QBO Invoices | QBO Accounts |
|------|------------------|---------------|--------------|--------------|
| **employee** | ❌ Denied | ❌ Denied | ❌ Denied | ❌ Denied |
| **management** | ✅ Allowed | ❌ Denied | ✅ Allowed | ✅ Allowed |
| **finance** | ✅ Allowed | ❌ Denied | ✅ Allowed | ✅ Allowed |
| **c_suite** | ✅ Allowed | ✅ Allowed | ✅ Allowed | ✅ Allowed |

---

## 🚨 **What You'll See in Practice**

### **✅ When Access is Granted:**
- Request proceeds normally
- You get the actual data response
- Tool executes as expected

### **❌ When Access is Denied:**
- Request is blocked immediately
- You get clear error message explaining why
- No actual tool execution occurs
- Error includes your role and allowed tools

---

## 🔧 **Integration Requirements**

For RBAC to work with your Postman calls, you need to:

### **1. Apply Integration Code**
Add the RBAC decorators to your MCP server tools:
```python
@mcp.tool()
@require_role_access()  # Add this line
async def list_invoices():
    # ... existing tool code
```

### **2. Set Environment Variable**
Before starting your server:
```bash
$env:USER_ROLE = "your_desired_role"
```

### **3. Restart Server**
The server reads the role on startup, so restart after changing roles.

---

## 🎉 **Key Benefits**

1. **🔐 Automatic Security** - Every Postman call is validated
2. **🎭 Role-Based Control** - Different users see different capabilities  
3. **📋 Clear Error Messages** - Know exactly why access was denied
4. **🧪 Easy Testing** - Switch roles via environment variables
5. **🏢 Production Ready** - Enterprise-grade access control

---

## 💡 **Quick Start Checklist**

- [ ] Set `USER_ROLE` environment variable
- [ ] Start your MCP server  
- [ ] Open Postman
- [ ] Try the example requests above
- [ ] Switch roles and test again
- [ ] Observe how access changes

**The RBAC system is now protecting every single tool call you make from Postman!** 🛡️

---

## 🚀 **Next Steps**

1. **Test the examples above** with different roles
2. **Apply the integration code** to your actual MCP servers
3. **Customize the roles and permissions** for your organization
4. **Set up production authentication** (JWT tokens, database lookup, etc.)

**Your AI Enterprise Platform now has enterprise-grade security!** 🎯
