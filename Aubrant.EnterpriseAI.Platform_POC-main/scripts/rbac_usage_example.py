#!/usr/bin/env python3
"""
RBAC Usage Example for AI Enterprise Platform
Demonstrates how to use the RBAC system in practice
"""

import os
import json
from rbac_manager import RBACManager, get_rbac_manager, check_tool_access

def demo_harvest_rbac():
    """Demonstrate Harvest RBAC usage"""
    print("=== Harvest RBAC Demo ===\n")
    
    # Initialize RBAC manager
    harvest_rbac = RBACManager('harvest')
    
    # Simulate different user roles
    test_scenarios = [
        ("c_suite", "list_invoices"),
        ("management", "list_time_entries"), 
        ("employee", "list_invoices"),
        ("finance", "get_invoice_summary"),
        ("contractor", "list_users")
    ]
    
    for role, tool in test_scenarios:
        print(f"Testing: {role} accessing {tool}")
        
        # Check access
        has_access, error_msg = harvest_rbac.check_and_enforce_access(role, tool)
        
        if has_access:
            print(f"  ✅ Access GRANTED")
            # In real implementation, you would call the actual tool here
            print(f"  📞 Would execute: {tool}()")
        else:
            print(f"  ❌ Access DENIED")
            print(f"  💬 Reason: {error_msg}")
        
        print()

def demo_quickbooks_rbac():
    """Demonstrate QuickBooks RBAC usage"""
    print("=== QuickBooks RBAC Demo ===\n")
    
    # Initialize RBAC manager
    qb_rbac = RBACManager('quickbooks')
    
    # Test query access
    test_queries = [
        ("finance", "Select * from Invoice"),
        ("sales", "Select * from Customer"),
        ("employee", "Select * from Invoice"),
        ("management", "Select * from Payment"),
        ("c_suite", "Select * from Account")
    ]
    
    for role, query in test_queries:
        print(f"Testing: {role} executing query")
        print(f"Query: {query}")
        
        # Check access
        has_access = qb_rbac.can_access_tool(role, query)
        
        if has_access:
            print(f"  ✅ Query ALLOWED")
            print(f"  📊 Would execute query and return results")
        else:
            print(f"  ❌ Query BLOCKED")
            allowed = qb_rbac.get_role_tools(role)
            print(f"  💬 Allowed patterns: {', '.join(allowed[:3])}...")
        
        print()

def demo_role_switching():
    """Demonstrate role switching via environment variable"""
    print("=== Role Switching Demo ===\n")
    
    roles = ["employee", "management", "finance", "c_suite"]
    
    for role in roles:
        print(f"🎭 Switching to role: {role}")
        os.environ["USER_ROLE"] = role
        
        # Get access summary for both services
        harvest_rbac = get_rbac_manager('harvest')
        qb_rbac = get_rbac_manager('quickbooks')
        
        if harvest_rbac:
            harvest_tools = len(harvest_rbac.get_role_tools(role))
            has_wildcard_harvest = "*" in harvest_rbac.get_role_tools(role)
            print(f"  🌾 Harvest: {harvest_tools} tools {'(unlimited)' if has_wildcard_harvest else '(limited)'}")
        
        if qb_rbac:
            qb_patterns = len(qb_rbac.get_role_tools(role))
            has_wildcard_qb = "*" in qb_rbac.get_role_tools(role)
            print(f"  💰 QuickBooks: {qb_patterns} patterns {'(unlimited)' if has_wildcard_qb else '(limited)'}")
        
        print()

def demo_practical_scenarios():
    """Demonstrate practical business scenarios"""
    print("=== Practical Business Scenarios ===\n")
    
    scenarios = [
        {
            "title": "Monthly Financial Review",
            "role": "finance",
            "tasks": [
                ("harvest", "list_unpaid_invoices"),
                ("harvest", "get_invoice_summary"),
                ("quickbooks", "Select * from Invoice where Balance > 0"),
                ("quickbooks", "Select * from Payment")
            ]
        },
        {
            "title": "Project Status Check",
            "role": "project_manager", 
            "tasks": [
                ("harvest", "list_projects"),
                ("harvest", "list_time_entries"),
                ("harvest", "get_unsubmitted_timesheets"),
                ("quickbooks", "Select * from Customer")
            ]
        },
        {
            "title": "Employee Time Tracking",
            "role": "employee",
            "tasks": [
                ("harvest", "create_time_entry"),
                ("harvest", "start_timer"),
                ("harvest", "stop_timer"),
                ("harvest", "list_invoices")  # This should fail
            ]
        }
    ]
    
    for scenario in scenarios:
        print(f"📋 Scenario: {scenario['title']}")
        print(f"👤 Role: {scenario['role']}")
        print()
        
        for service, task in scenario['tasks']:
            # Check access
            has_access, error_msg = check_tool_access(service, scenario['role'], task)
            
            if has_access:
                print(f"  ✅ {service}: {task}")
            else:
                print(f"  ❌ {service}: {task}")
                print(f"     💬 {error_msg}")
        
        print()

def demo_security_audit():
    """Demonstrate security audit capabilities"""
    print("=== Security Audit Demo ===\n")
    
    # Audit all roles for sensitive operations
    sensitive_operations = [
        ("harvest", "list_invoices"),
        ("harvest", "list_users"),
        ("quickbooks", "Select * from Invoice"),
        ("quickbooks", "Select * from Account")
    ]
    
    all_roles = ["c_suite", "senior_management", "management", "finance", "sales", "employee", "contractor"]
    
    print("🔍 Security Audit Report")
    print("=" * 50)
    
    for service, operation in sensitive_operations:
        print(f"\n📊 Operation: {service} - {operation}")
        print("Roles with access:")
        
        authorized_roles = []
        for role in all_roles:
            has_access, _ = check_tool_access(service, role, operation)
            if has_access:
                authorized_roles.append(role)
        
        if authorized_roles:
            for role in authorized_roles:
                print(f"  ✅ {role}")
        else:
            print("  ❌ No roles have access")
    
    print()

def main():
    """Main demonstration function"""
    print("🔐 RBAC System Usage Examples")
    print("=" * 50)
    print()
    
    # Run all demos
    demo_harvest_rbac()
    demo_quickbooks_rbac()
    demo_role_switching()
    demo_practical_scenarios()
    demo_security_audit()
    
    print("🎯 RBAC Demo Complete!")
    print()
    print("💡 Key Takeaways:")
    print("  • RBAC controls access at tool and query levels")
    print("  • Roles can be switched via USER_ROLE environment variable")
    print("  • Access is validated in real-time for every operation")
    print("  • Comprehensive audit capabilities for security compliance")
    print("  • Easy integration with existing MCP servers")

if __name__ == "__main__":
    main()
