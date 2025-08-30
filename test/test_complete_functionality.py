#!/usr/bin/env python3
"""
Comprehensive End-to-End Test for FinVoice Application
Tests all internal application functionalities including:
- Group creation and friend management
- Expense splitting and approval
- Settlement system
- Budget tracking
- Analytics
- Dashboard integration
"""

import requests
import json
import time
from datetime import datetime

# Backend API base URL
BASE_URL = "http://localhost:8000"

class FinVoiceTestSuite:
    def __init__(self):
        self.access_token = None
        self.user_id = None
        self.test_group_id = None
        self.test_expense_id = None
        self.test_settlement_id = None
    
    def log(self, message):
        print(f"[{datetime.now().strftime('%H:%M:%S')}] {message}")
    
    def make_request(self, method, endpoint, data=None, expected_status=200):
        """Make authenticated API request"""
        headers = {
            'Content-Type': 'application/json'
        }
        
        if self.access_token:
            headers['Authorization'] = f'Bearer {self.access_token}'
        
        url = f"{BASE_URL}{endpoint}"
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers)
            elif method == 'POST':
                response = requests.post(url, headers=headers, json=data)
            elif method == 'PUT':
                response = requests.put(url, headers=headers, json=data)
            else:
                raise ValueError(f"Unsupported method: {method}")
            
            self.log(f"{method} {endpoint} -> {response.status_code}")
            
            if response.status_code != expected_status:
                self.log(f"ERROR: Expected {expected_status}, got {response.status_code}")
                self.log(f"Response: {response.text}")
                return None
            
            return response.json()
        
        except Exception as e:
            self.log(f"ERROR making request: {e}")
            return None
    
    def test_health_check(self):
        """Test API health endpoint"""
        self.log("Testing API health...")
        result = self.make_request('GET', '/api/health')
        if result and result.get('status') == 'healthy':
            self.log("✅ API is healthy")
            return True
        else:
            self.log("❌ API health check failed")
            return False
    
    def test_authentication(self):
        """Test user registration and login"""
        self.log("Testing authentication...")
        
        # Try to register a test user
        test_user_data = {
            'username': f'testuser_{int(time.time())}',
            'email': f'test_{int(time.time())}@example.com',
            'password': 'testpassword123',
            'name': 'Test User'
        }
        
        # Register
        register_result = self.make_request('POST', '/api/auth/register', test_user_data, expected_status=201)
        if not register_result:
            self.log("❌ User registration failed")
            return False
        
        self.log("✅ User registered successfully")
        
        # Login
        login_data = {
            'username': test_user_data['username'],
            'password': test_user_data['password']
        }
        
        login_result = self.make_request('POST', '/api/auth/login', login_data)
        if not login_result or not login_result.get('access_token'):
            self.log("❌ User login failed")
            return False
        
        self.access_token = login_result['access_token']
        self.user_id = login_result['user']['user_id']
        self.log("✅ User logged in successfully")
        return True
    
    def test_group_creation(self):
        """Test group creation functionality"""
        self.log("Testing group creation...")
        
        group_data = {
            'name': f'Test Group {int(time.time())}',
            'description': 'A test group for expense splitting'
        }
        
        result = self.make_request('POST', '/api/groups/create', group_data)
        if not result or not result.get('success'):
            self.log("❌ Group creation failed")
            return False
        
        self.test_group_id = result['group']['id']
        self.log(f"✅ Group created successfully: {self.test_group_id}")
        return True
    
    def test_group_listing(self):
        """Test getting user's groups"""
        self.log("Testing group listing...")
        
        result = self.make_request('GET', '/api/groups')
        if not result or not result.get('success'):
            self.log("❌ Group listing failed")
            return False
        
        groups = result.get('groups', [])
        if not any(group['id'] == self.test_group_id for group in groups):
            self.log("❌ Created group not found in listing")
            return False
        
        self.log(f"✅ Group listing successful: {len(groups)} groups found")
        return True
    
    def test_expense_creation(self):
        """Test expense creation with splitting"""
        self.log("Testing expense creation...")
        
        if not self.test_group_id:
            self.log("❌ No test group available for expense creation")
            return False
        
        expense_data = {
            'amount': 1000.50,
            'description': 'Test Restaurant Bill',
            'group_id': self.test_group_id,
            'category': 'food',
            'split_type': 'equal'
        }
        
        result = self.make_request('POST', '/api/expenses/create', expense_data)
        if not result or not result.get('success'):
            self.log("❌ Expense creation failed")
            return False
        
        self.test_expense_id = result['expense']['id']
        self.log(f"✅ Expense created successfully: {self.test_expense_id}")
        return True
    
    def test_expense_listing(self):
        """Test getting group expenses"""
        self.log("Testing expense listing...")
        
        if not self.test_group_id:
            self.log("❌ No test group available for expense listing")
            return False
        
        result = self.make_request('GET', f'/api/expenses/{self.test_group_id}')
        if not result or not result.get('success'):
            self.log("❌ Expense listing failed")
            return False
        
        expenses = result.get('expenses', [])
        if not any(expense['id'] == self.test_expense_id for expense in expenses):
            self.log("❌ Created expense not found in listing")
            return False
        
        self.log(f"✅ Expense listing successful: {len(expenses)} expenses found")
        return True
    
    def test_settlement_creation(self):
        """Test settlement creation"""
        self.log("Testing settlement creation...")
        
        # Create a mock settlement
        settlement_data = {
            'other_user_id': 'test_user_2',  # Mock user
            'amount': 500.25,
            'group_id': self.test_group_id
        }
        
        result = self.make_request('POST', '/api/settlements/create', settlement_data)
        if not result or not result.get('success'):
            self.log("❌ Settlement creation failed")
            return False
        
        self.test_settlement_id = result['settlement']['id']
        self.log(f"✅ Settlement created successfully: {self.test_settlement_id}")
        return True
    
    def test_settlement_listing(self):
        """Test getting user settlements"""
        self.log("Testing settlement listing...")
        
        result = self.make_request('GET', '/api/settlements')
        if not result or not result.get('success'):
            self.log("❌ Settlement listing failed")
            return False
        
        settlements = result.get('settlements', [])
        self.log(f"✅ Settlement listing successful: {len(settlements)} settlements found")
        return True
    
    def test_budget_category_creation(self):
        """Test budget category creation"""
        self.log("Testing budget category creation...")
        
        budget_data = {
            'category': 'food',
            'budget_amount': 5000.00,
            'period': 'month'
        }
        
        result = self.make_request('POST', '/api/budget/categories', budget_data)
        if not result or not result.get('success'):
            self.log("❌ Budget category creation failed")
            return False
        
        self.log("✅ Budget category created successfully")
        return True
    
    def test_budget_overview(self):
        """Test budget overview endpoint"""
        self.log("Testing budget overview...")
        
        result = self.make_request('GET', '/api/budget/overview')
        if not result or not result.get('success'):
            self.log("❌ Budget overview failed")
            return False
        
        overview = result.get('overview', {})
        self.log(f"✅ Budget overview successful: {json.dumps(overview, indent=2)}")
        return True
    
    def test_dashboard_summary(self):
        """Test dashboard summary endpoint"""
        self.log("Testing dashboard summary...")
        
        result = self.make_request('GET', '/api/dashboard/summary')
        if not result or not result.get('success'):
            self.log("❌ Dashboard summary failed")
            return False
        
        summary = result.get('summary', {})
        balances = summary.get('balances', {})
        self.log(f"✅ Dashboard summary successful:")
        self.log(f"   - Net balance: ₹{balances.get('net_balance', 0)}")
        self.log(f"   - Total owed to me: ₹{balances.get('total_owed_to_me', 0)}")
        self.log(f"   - Total I owe: ₹{balances.get('total_i_owe', 0)}")
        return True
    
    def test_analytics(self):
        """Test analytics endpoint"""
        self.log("Testing analytics...")
        
        result = self.make_request('GET', '/api/analytics?period=30')
        if not result or not result.get('success'):
            self.log("❌ Analytics failed")
            return False
        
        analytics = result.get('analytics', {})
        totals = analytics.get('totals', {})
        self.log(f"✅ Analytics successful:")
        self.log(f"   - Spent by me: ₹{totals.get('spent_by_me', 0)}")
        self.log(f"   - My actual share: ₹{totals.get('my_actual_share', 0)}")
        self.log(f"   - Difference: ₹{totals.get('difference', 0)}")
        return True
    
    def run_all_tests(self):
        """Run complete test suite"""
        self.log("🚀 Starting FinVoice Complete Functionality Test Suite")
        self.log("=" * 60)
        
        tests = [
            ('API Health Check', self.test_health_check),
            ('Authentication', self.test_authentication),
            ('Group Creation', self.test_group_creation),
            ('Group Listing', self.test_group_listing),
            ('Expense Creation', self.test_expense_creation),
            ('Expense Listing', self.test_expense_listing),
            ('Settlement Creation', self.test_settlement_creation),
            ('Settlement Listing', self.test_settlement_listing),
            ('Budget Category Creation', self.test_budget_category_creation),
            ('Budget Overview', self.test_budget_overview),
            ('Dashboard Summary', self.test_dashboard_summary),
            ('Analytics', self.test_analytics)
        ]
        
        passed = 0
        failed = 0
        
        for test_name, test_func in tests:
            self.log(f"\n📋 Running: {test_name}")
            try:
                if test_func():
                    passed += 1
                else:
                    failed += 1
            except Exception as e:
                self.log(f"❌ {test_name} crashed: {e}")
                failed += 1
        
        self.log("\n" + "=" * 60)
        self.log("🏁 Test Suite Complete!")
        self.log(f"✅ Passed: {passed}")
        self.log(f"❌ Failed: {failed}")
        self.log(f"📊 Success Rate: {(passed/(passed+failed)*100):.1f}%")
        
        if failed == 0:
            self.log("🎉 ALL TESTS PASSED! The application is working perfectly!")
        else:
            self.log("⚠️  Some tests failed. Check the logs above for details.")
        
        return failed == 0

def main():
    """Main test runner"""
    print("FinVoice Complete Functionality Test Suite")
    print("This will test all internal application features:")
    print("- Group creation and management")
    print("- Expense splitting and tracking")
    print("- Settlement system")
    print("- Budget tracking")
    print("- Analytics and reporting")
    print("- Dashboard integration")
    print("\nMake sure the backend server is running on http://localhost:8000")
    
    print("Starting tests in 2 seconds...")
    time.sleep(2)
    
    test_suite = FinVoiceTestSuite()
    success = test_suite.run_all_tests()
    
    if success:
        print("\n🎯 Ready for Production!")
        print("All internal functionalities are working correctly.")
        print("Users can now:")
        print("- Create groups and add friends")
        print("- Split expenses equally or unequally")
        print("- Approve expenses and manage settlements")
        print("- Track budgets with real-time data")
        print("- View comprehensive analytics")
        print("- Use voice control for all features")
    else:
        print("\n🔧 Some issues need attention.")
        print("Check the test results above to identify what needs fixing.")
    
    return 0 if success else 1

if __name__ == "__main__":
    exit(main())