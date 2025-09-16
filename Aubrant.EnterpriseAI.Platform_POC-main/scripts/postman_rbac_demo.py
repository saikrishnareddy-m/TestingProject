#!/usr/bin/env python3
"""
Postman RBAC Demo Script
Demonstrates how RBAC works when calling MCP servers via Postman
"""

import os
import json
import subprocess
import time
from pathlib import Path

def create_postman_examples():
    """Create Postman request examples for different roles"""
    
    examples = {
        "harvest_examples": {
            "description": "Harvest MCP Server RBAC Examples",
            "base_url": "http://localhost:3000",  # Adjust based on your setup
            "examples": [
                {
                    "name": "Get User Permissions",
                    "method": "POST",
                    "body": {
                        "jsonrpc": "2.0",
                        "id": 1,
                        "method": "tools/call",
                        "params": {
                            "name": "get_user_permissions"
                        }
                    },
                    "description": "Get current user's permissions and access summary"
                },
                {
                    "name": "List Available Roles",
                    "method": "POST", 
                    "body": {
                        "jsonrpc": "2.0",
                        "id": 2,
                        "method": "tools/call",
                        "params": {
                            "name": "list_available_roles"
                        }
                    },
                    "description": "List all available roles in the system"
                },
                {
                    "name": "List Time Entries (Allowed for most roles)",
                    "method": "POST",
                    "body": {
                        "jsonrpc": "2.0",
                        "id": 3,
                        "method": "tools/call",
                        "params": {
                            "name": "list_time_entries"
                        }
                    },
                    "description": "Should work for management, employee, etc."
                },
                {
                    "name": "List Invoices (Restricted)",
                    "method": "POST",
                    "body": {
                        "jsonrpc": "2.0",
                        "id": 4,
                        "method": "tools/call",
                        "params": {
                            "name": "list_invoices"
                        }
                    },
                    "description": "Only works for c_suite, senior_management, management, finance"
                },
                {
                    "name": "List Users (Highly Restricted)",
                    "method": "POST",
                    "body": {
                        "jsonrpc": "2.0",
                        "id": 5,
                        "method": "tools/call",
                        "params": {
                            "name": "list_users"
                        }
                    },
                    "description": "Only works for c_suite, senior_management, hr"
                }
            ]
        },
        "quickbooks_examples": {
            "description": "QuickBooks MCP Server RBAC Examples",
            "base_url": "http://localhost:3001",  # Adjust based on your setup
            "examples": [
                {
                    "name": "Get QBO User Permissions",
                    "method": "POST",
                    "body": {
                        "jsonrpc": "2.0",
                        "id": 1,
                        "method": "tools/call",
                        "params": {
                            "name": "get_qbo_user_permissions"
                        }
                    },
                    "description": "Get current user's QuickBooks permissions"
                },
                {
                    "name": "List Allowed Queries",
                    "method": "POST",
                    "body": {
                        "jsonrpc": "2.0",
                        "id": 2,
                        "method": "tools/call",
                        "params": {
                            "name": "get_allowed_queries"
                        }
                    },
                    "description": "Get list of queries allowed for current role"
                },
                {
                    "name": "Query Invoices (Finance/Management)",
                    "method": "POST",
                    "body": {
                        "jsonrpc": "2.0",
                        "id": 3,
                        "method": "tools/call",
                        "params": {
                            "name": "quickbooks_query",
                            "arguments": {
                                "query": "Select * from Invoice"
                            }
                        }
                    },
                    "description": "Should work for finance, management, c_suite roles"
                },
                {
                    "name": "Query Customers (Sales/Finance)",
                    "method": "POST",
                    "body": {
                        "jsonrpc": "2.0",
                        "id": 4,
                        "method": "tools/call",
                        "params": {
                            "name": "quickbooks_query",
                            "arguments": {
                                "query": "Select * from Customer"
                            }
                        }
                    },
                    "description": "Should work for sales, finance, management roles"
                },
                {
                    "name": "Validate Query Access",
                    "method": "POST",
                    "body": {
                        "jsonrpc": "2.0",
                        "id": 5,
                        "method": "tools/call",
                        "params": {
                            "name": "validate_query_access",
                            "arguments": {
                                "query": "Select * from Account"
                            }
                        }
                    },
                    "description": "Check if current role can access Account data"
                }
            ]
        }
    }
    
    return examples

def demonstrate_role_switching():
    """Demonstrate how changing USER_ROLE affects Postman calls"""
    
    print("🎭 RBAC Role Switching Demonstration")
    print("=" * 50)
    print()
    
    print("💡 How it works:")
    print("1. Set USER_ROLE environment variable")
    print("2. Restart MCP server")
    print("3. Make Postman calls")
    print("4. RBAC validates access based on current role")
    print()
    
    roles_to_test = [
        {
            "role": "employee",
            "description": "Limited access - basic time tracking only",
            "expected_access": {
                "list_time_entries": "✅ Allowed",
                "list_invoices": "❌ Denied",
                "list_users": "❌ Denied"
            }
        },
        {
            "role": "management", 
            "description": "Moderate access - project oversight",
            "expected_access": {
                "list_time_entries": "✅ Allowed",
                "list_invoices": "✅ Allowed", 
                "list_users": "❌ Denied"
            }
        },
        {
            "role": "finance",
            "description": "Financial focus - invoice access",
            "expected_access": {
                "list_time_entries": "✅ Allowed",
                "list_invoices": "✅ Allowed",
                "list_users": "❌ Denied"
            }
        },
        {
            "role": "c_suite",
            "description": "Full access - everything allowed",
            "expected_access": {
                "list_time_entries": "✅ Allowed",
                "list_invoices": "✅ Allowed",
                "list_users": "✅ Allowed"
            }
        }
    ]
    
    for role_info in roles_to_test:
        print(f"🎭 Role: {role_info['role']}")
        print(f"📝 Description: {role_info['description']}")
        print(f"🔐 Expected Access:")
        for tool, access in role_info['expected_access'].items():
            print(f"   {tool}: {access}")
        print()
        print(f"💻 Command to set role:")
        print(f"   set USER_ROLE={role_info['role']}")
        print(f"   # Then restart your MCP server")
        print()

def create_postman_collection():
    """Create a complete Postman collection for RBAC testing"""
    
    collection = {
        "info": {
            "name": "AI Enterprise Platform - RBAC Testing",
            "description": "Test Role-Based Access Control for Harvest and QuickBooks MCP servers",
            "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"
        },
        "variable": [
            {
                "key": "harvest_base_url",
                "value": "http://localhost:3000",
                "description": "Harvest MCP Server URL"
            },
            {
                "key": "qbo_base_url", 
                "value": "http://localhost:3001",
                "description": "QuickBooks MCP Server URL"
            }
        ],
        "item": []
    }
    
    # Add Harvest requests
    harvest_folder = {
        "name": "Harvest MCP - RBAC Tests",
        "description": "Test RBAC functionality for Harvest MCP server",
        "item": []
    }
    
    # Add QuickBooks requests
    qbo_folder = {
        "name": "QuickBooks MCP - RBAC Tests", 
        "description": "Test RBAC functionality for QuickBooks MCP server",
        "item": []
    }
    
    examples = create_postman_examples()
    
    # Build Harvest requests
    for example in examples["harvest_examples"]["examples"]:
        request = {
            "name": example["name"],
            "request": {
                "method": example["method"],
                "header": [
                    {
                        "key": "Content-Type",
                        "value": "application/json"
                    }
                ],
                "body": {
                    "mode": "raw",
                    "raw": json.dumps(example["body"], indent=2)
                },
                "url": {
                    "raw": "{{harvest_base_url}}/mcp",
                    "host": ["{{harvest_base_url}}"],
                    "path": ["mcp"]
                },
                "description": example["description"]
            }
        }
        harvest_folder["item"].append(request)
    
    # Build QuickBooks requests
    for example in examples["quickbooks_examples"]["examples"]:
        request = {
            "name": example["name"],
            "request": {
                "method": example["method"],
                "header": [
                    {
                        "key": "Content-Type",
                        "value": "application/json"
                    }
                ],
                "body": {
                    "mode": "raw",
                    "raw": json.dumps(example["body"], indent=2)
                },
                "url": {
                    "raw": "{{qbo_base_url}}/mcp",
                    "host": ["{{qbo_base_url}}"],
                    "path": ["mcp"]
                },
                "description": example["description"]
            }
        }
        qbo_folder["item"].append(request)
    
    collection["item"] = [harvest_folder, qbo_folder]
    
    return collection

def explain_rbac_flow():
    """Explain the detailed RBAC flow for Postman calls"""
    
    print("🔐 RBAC Flow for Postman Calls")
    print("=" * 40)
    print()
    
    flow_steps = [
        {
            "step": 1,
            "title": "Postman Request",
            "description": "You send a JSON-RPC request to the MCP server",
            "example": '''{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "tools/call",
  "params": {
    "name": "list_invoices"
  }
}'''
        },
        {
            "step": 2,
            "title": "RBAC Interception",
            "description": "The @require_role_access() decorator intercepts the call",
            "technical": "Decorator wraps the tool function and runs before execution"
        },
        {
            "step": 3,
            "title": "Role Detection",
            "description": "System reads USER_ROLE environment variable",
            "example": "user_role = os.environ.get('USER_ROLE', 'employee')"
        },
        {
            "step": 4,
            "title": "Permission Check",
            "description": "RBAC manager validates role has access to the tool",
            "technical": "rbac_manager.check_and_enforce_access(role, tool_name)"
        },
        {
            "step": 5,
            "title": "Decision",
            "description": "Either grant access or return error",
            "outcomes": [
                "✅ Access granted → Execute original tool function",
                "❌ Access denied → Return error JSON response"
            ]
        }
    ]
    
    for step_info in flow_steps:
        print(f"📍 Step {step_info['step']}: {step_info['title']}")
        print(f"   {step_info['description']}")
        
        if "example" in step_info:
            print(f"   Example: {step_info['example']}")
        
        if "technical" in step_info:
            print(f"   Technical: {step_info['technical']}")
        
        if "outcomes" in step_info:
            print(f"   Outcomes:")
            for outcome in step_info['outcomes']:
                print(f"   {outcome}")
        
        print()

def main():
    """Main demonstration function"""
    
    print("🚀 Postman RBAC Integration Guide")
    print("=" * 50)
    print()
    
    # Explain the flow
    explain_rbac_flow()
    
    # Demonstrate role switching
    demonstrate_role_switching()
    
    # Create Postman collection
    collection = create_postman_collection()
    
    # Save collection to file
    collection_file = Path("postman_rbac_collection.json")
    with open(collection_file, 'w') as f:
        json.dump(collection, f, indent=2)
    
    print(f"📁 Postman Collection Created: {collection_file}")
    print("   Import this into Postman to test RBAC functionality")
    print()
    
    # Create examples
    examples = create_postman_examples()
    examples_file = Path("postman_rbac_examples.json")
    with open(examples_file, 'w') as f:
        json.dump(examples, f, indent=2)
    
    print(f"📋 Request Examples Created: {examples_file}")
    print()
    
    print("🎯 Quick Start:")
    print("1. Set USER_ROLE environment variable")
    print("2. Start your MCP server")
    print("3. Import the Postman collection") 
    print("4. Test different requests with different roles")
    print("5. Observe how RBAC controls access")

if __name__ == "__main__":
    main()
