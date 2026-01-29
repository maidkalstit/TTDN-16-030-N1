#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Data Refresh Script - Recompute Financial Fields
=================================================

This script recomputes total_contract_value for all Partners
and total_sales for all Employees to include liquidated contracts.

Usage:
------
Method 1 - Odoo Shell:
    ./odoo-bin shell -d YOUR_DATABASE -c YOUR_CONFIG.conf
    >>> exec(open('/path/to/refresh_financial_data.py').read())

Method 2 - Run as Server Action:
    Copy the code from the server_action_code() function below
    and create a Server Action in Odoo:
    Settings > Technical > Server Actions > Create
    
Method 3 - Direct Python execution (if odoo-bin is in path):
    python refresh_financial_data.py
"""

def refresh_all_financial_data(env):
    """
    Recompute financial fields for all Partners and Employees
    
    Args:
        env: Odoo environment object
    """
    print("\n" + "="*60)
    print("🔄 Starting Financial Data Refresh...")
    print("="*60 + "\n")
    
    # === STEP 1: Recompute Partner Contract Values ===
    print("📊 Step 1: Recomputing Partner Contract Values...")
    Partner = env['res.partner']
    all_partners = Partner.search([])
    partner_count = len(all_partners)
    
    print(f"   Found {partner_count} partners to process")
    
    # Force recomputation by invalidating the cache
    all_partners.invalidate_cache(fnames=['total_contract_value'])
    all_partners._compute_total_contract_value()
    
    # Count how many have contracts
    partners_with_contracts = Partner.search([('total_contract_value', '>', 0)])
    print(f"   ✓ {len(partners_with_contracts)} partners have contract values > 0")
    print(f"   ✓ Total contract value across all partners: {sum(partners_with_contracts.mapped('total_contract_value')):,.0f} VND\n")
    
    # === STEP 2: Recompute Employee Sales ===
    print("💼 Step 2: Recomputing Employee Sales...")
    Employee = env['nhan_vien']
    all_employees = Employee.search([])
    employee_count = len(all_employees)
    
    print(f"   Found {employee_count} employees to process")
    
    # Force recomputation by invalidating the cache
    all_employees.invalidate_cache(fnames=['total_sales'])
    all_employees._compute_total_sales()
    
    # Count how many have sales
    employees_with_sales = Employee.search([('total_sales', '>', 0)])
    print(f"   ✓ {len(employees_with_sales)} employees have sales > 0")
    print(f"   ✓ Total sales across all employees: {sum(employees_with_sales.mapped('total_sales')):,.0f} VND\n")
    
    # === STEP 3: Display Summary ===
    print("="*60)
    print("✅ Financial Data Refresh Complete!")
    print("="*60)
    print(f"\nSummary:")
    print(f"  - Partners processed: {partner_count}")
    print(f"  - Partners with contracts: {len(partners_with_contracts)}")
    print(f"  - Employees processed: {employee_count}")
    print(f"  - Employees with sales: {len(employees_with_sales)}")
    print(f"\n💰 Revenue now includes both 'hieu_luc' and 'da_thanh_ly' contracts")
    print("="*60 + "\n")


def server_action_code():
    """
    Code for Odoo Server Action
    
    To use:
    1. Go to Settings > Technical > Server Actions
    2. Create new Server Action
    3. Set Model to 'res.partner' or 'nhan_vien'
    4. Set Action Type to 'Execute Python Code'
    5. Paste the code below into the 'Python Code' field
    """
    code = """
# Recompute Partner Contract Values
Partner = env['res.partner']
all_partners = Partner.search([])
all_partners.invalidate_cache(fnames=['total_contract_value'])
all_partners._compute_total_contract_value()

# Recompute Employee Sales
Employee = env['nhan_vien']
all_employees = Employee.search([])
all_employees.invalidate_cache(fnames=['total_sales'])
all_employees._compute_total_sales()

# Log success
import logging
_logger = logging.getLogger(__name__)
_logger.info("✅ Financial data refresh completed successfully")

# Show notification
raise UserError("✅ Đã cập nhật lại dữ liệu tài chính cho tất cả Khách hàng và Nhân viên!")
"""
    return code


# If running from Odoo shell, env will be available
if __name__ == "__main__" or 'env' in dir():
    try:
        # This will work if run from odoo shell
        refresh_all_financial_data(env)
    except NameError:
        print("\n⚠️  This script must be run from Odoo shell")
        print("\nUsage:")
        print("  ./odoo-bin shell -d YOUR_DATABASE -c YOUR_CONFIG.conf")
        print("  >>> exec(open('refresh_financial_data.py').read())")
        print("\nOr create a Server Action with the code from server_action_code()")
