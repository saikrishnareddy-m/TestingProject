#!/usr/bin/env python3
"""
Simulate Postman Calls to demonstrate RBAC behavior
Shows exactly what responses you would get for different roles and tool calls
"""

import os
import json
from rbac_manager import RBACManager

def simulate_harvest_call(role, tool_name):
    """Simulate a Postman call to Harvest MCP server"""
    print(f"🌐 Simulating Postman POST to Harvest MCP Server")
    print(f"📋 Request Body:")
    
    request_body = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {
            "name": tool_name
        }
    }
    
    print(json.dumps(request_body, indent=2))
    print()
    
    # Simulate RBAC check
    rbac = RBACManager('harvest')
    has_access, error_msg = rbac.check_and_enforce_access(role, tool_name)
    
    print(f"🔐 RBAC Processing:")
    print(f"   Role: {role}")
    print(f"   Tool: {tool_name}")
    print(f"   Access: {'✅ GRANTED' if has_access else '❌ DENIED'}")
    print()
    
    if has_access:
        print(f"📤 Response (Success):")
        response = {
            "jsonrpc": "2.0",
            "id": 1,
            "result": {
                "message": f"✅ Tool '{tool_name}' executed successfully",
                "data": "... actual tool response data would be here ...",
                "role": role,
                "access_granted": True
            }
        }
    else:
        print(f"📤 Response (Access Denied):")
        response = {
            "jsonrpc": "2.0",
            "id": 1,
            "result": {
                "error": "Access Denied",
                "message": error_msg,
                "role": role,
                "tool": tool_name
            }
        }
    
    print(json.dumps(response, indent=2))
    print()

def simulate_quickbooks_call(role, query):
    """Simulate a Postman call to QuickBooks MCP server"""
    print(f"🌐 Simulating Postman POST to QuickBooks MCP Server")
    print(f"📋 Request Body:")
    
    request_body = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {
            "name": "quickbooks_query",
            "arguments": {
                "query": query
            }
        }
    }
    
    print(json.dumps(request_body, indent=2))
    print()
    
    # Simulate RBAC check for QuickBooks
    rbac = RBACManager('quickbooks')
    has_access = rbac.can_access_tool(role, query) or rbac.can_access_tool(role, "quickbooks_query")
    
    print(f"🔐 RBAC Processing:")
    print(f"   Role: {role}")
    print(f"   Query: {query}")
    print(f"   Access: {'✅ GRANTED' if has_access else '❌ DENIED'}")
    print()
    
    if has_access:
        print(f"📤 Response (Success):")
        response = {
            "jsonrpc": "2.0",
            "id": 1,
            "result": {
                "QueryResponse": {
                    "Invoice": [
                        "... actual QuickBooks data would be here ..."
                    ]
                },
                "role": role,
                "query": query,
                "access_granted": True
            }
        }
    else:
        allowed_patterns = rbac.get_role_tools(role)
        error_msg = f"Access Denied: Role '{role}' does not have permission to execute query: '{query}'. Allowed patterns: {', '.join(allowed_patterns[:3])}..."
        
        print(f"📤 Response (Access Denied):")
        response = {
            "jsonrpc": "2.0",
            "id": 1,
            "result": {
                "error": "Access Denied",
                "message": error_msg,
                "role": role,
                "query": query
            }
        }
    
    print(json.dumps(response, indent=2))
    print()

def main():
    """Demonstrate RBAC behavior for different roles and requests"""
    
    print("🚀 RBAC Postman Call Simulation")
    print("=" * 50)
    print()
    
    # Test scenarios
    scenarios = [
        {
            "title": "Employee trying to access invoices (Should be DENIED)",
            "role": "employee",
            "service": "harvest",
            "action": "list_invoices"
        },
        {
            "title": "Employee accessing time entries (Should be ALLOWED)",
            "role": "employee", 
            "service": "harvest",
            "action": "list_time_entries"
        },
        {
            "title": "Management accessing invoices (Should be ALLOWED)",
            "role": "management",
            "service": "harvest", 
            "action": "list_invoices"
        },
        {
            "title": "Finance querying invoices in QuickBooks (Should be ALLOWED)",
            "role": "finance",
            "service": "quickbooks",
            "action": "Select * from Invoice"
        },
        {
            "title": "Employee querying invoices in QuickBooks (Should be DENIED)",
            "role": "employee",
            "service": "quickbooks",
            "action": "Select * from Invoice"
        },
        {
            "title": "C-Suite accessing anything (Should be ALLOWED - wildcard)",
            "role": "c_suite",
            "service": "harvest",
            "action": "list_users"
        }
    ]
    
    for i, scenario in enumerate(scenarios, 1):
        print(f"🧪 Test {i}: {scenario['title']}")
        print("-" * 60)
        
        if scenario['service'] == 'harvest':
            simulate_harvest_call(scenario['role'], scenario['action'])
        else:
            simulate_quickbooks_call(scenario['role'], scenario['action'])
        
        print()

    # Show current environment setup
    print("🔧 Current Environment Setup:")
    print(f"   USER_ROLE = {os.environ.get('USER_ROLE', 'Not set')}")
    print()
    
    print("💡 To test with Postman:")
    print("1. Set USER_ROLE environment variable")
    print("2. Start your MCP server")
    print("3. Use the request bodies shown above in Postman")
    print("4. Observe how RBAC controls access")

if __name__ == "__main__":
    main()
