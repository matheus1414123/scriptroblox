import requests
import sys
import json
from datetime import datetime
import os

class ComprehensiveAPITester:
    def __init__(self, base_url="https://filehub-48.preview.emergentagent.com/api"):
        self.base_url = base_url
        self.admin_token = None
        self.user_token = None
        self.test_post_id = None
        self.test_comment_id = None
        self.tests_run = 0
        self.tests_passed = 0
        self.failed_tests = []

    def log_result(self, test_name, success, details=""):
        """Log test result"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
            print(f"✅ {test_name} - PASSED")
        else:
            print(f"❌ {test_name} - FAILED: {details}")
            self.failed_tests.append({"test": test_name, "error": details})

    def run_test(self, name, method, endpoint, expected_status, data=None, headers=None, files=None):
        """Run a single API test"""
        url = f"{self.base_url}/{endpoint}"
        test_headers = {'Content-Type': 'application/json'}
        
        if headers:
            test_headers.update(headers)
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=test_headers, params=data)
            elif method == 'POST':
                if files:
                    # Remove Content-Type for multipart/form-data
                    test_headers.pop('Content-Type', None)
                    response = requests.post(url, data=data, files=files, headers=test_headers)
                else:
                    response = requests.post(url, json=data, headers=test_headers)
            elif method == 'PUT':
                if files:
                    test_headers.pop('Content-Type', None)
                    response = requests.put(url, data=data, files=files, headers=test_headers)
                else:
                    response = requests.put(url, json=data, headers=test_headers)
            elif method == 'DELETE':
                response = requests.delete(url, headers=test_headers)

            success = response.status_code == expected_status
            
            if success:
                self.log_result(name, True)
                try:
                    return True, response.json() if response.content else {}
                except:
                    return True, {}
            else:
                error_msg = f"Expected {expected_status}, got {response.status_code}"
                try:
                    error_detail = response.json().get('detail', '')
                    if error_detail:
                        error_msg += f" - {error_detail}"
                except:
                    pass
                self.log_result(name, False, error_msg)
                return False, {}

        except Exception as e:
            self.log_result(name, False, str(e))
            return False, {}

    def test_admin_login(self):
        """Test admin login"""
        success, response = self.run_test(
            "Admin Login",
            "POST",
            "auth/login",
            200,
            data={"email": "matheus1414131@admin.com", "password": "1234Masatata*"}
        )
        if success and 'access_token' in response:
            self.admin_token = response['access_token']
            return True
        return False

    def test_user_registration(self):
        """Test user registration"""
        timestamp = datetime.now().strftime('%H%M%S')
        success, response = self.run_test(
            "User Registration",
            "POST",
            "auth/register",
            200,
            data={
                "username": f"testuser_{timestamp}",
                "email": f"test_{timestamp}@example.com",
                "password": "TestPass123!"
            }
        )
        if success and 'access_token' in response:
            self.user_token = response['access_token']
            return True
        return False

    def test_user_login(self):
        """Test user login with registered user"""
        timestamp = datetime.now().strftime('%H%M%S')
        # First register a user
        reg_success, reg_response = self.run_test(
            "User Registration for Login Test",
            "POST",
            "auth/register",
            200,
            data={
                "username": f"logintest_{timestamp}",
                "email": f"logintest_{timestamp}@example.com",
                "password": "TestPass123!"
            }
        )
        
        if reg_success:
            # Now test login
            success, response = self.run_test(
                "User Login",
                "POST",
                "auth/login",
                200,
                data={
                    "email": f"logintest_{timestamp}@example.com",
                    "password": "TestPass123!"
                }
            )
            return success
        return False

    def test_get_me(self):
        """Test get current user"""
        if not self.admin_token:
            self.log_result("Get Current User", False, "No admin token available")
            return False
        
        success, response = self.run_test(
            "Get Current User",
            "GET",
            "auth/me",
            200,
            headers={'Authorization': f'Bearer {self.admin_token}'}
        )
        return success

    def test_create_post(self):
        """Test creating a post"""
        if not self.admin_token:
            self.log_result("Create Post", False, "No admin token available")
            return False

        # Create a simple text file for testing
        test_file_content = "This is a test file content"
        files = {'files': ('test.txt', test_file_content, 'text/plain')}
        
        data = {
            'title': 'Test Post',
            'description': 'This is a test post description',
            'tags': 'test, automation',
            'categories': 'Testing',
            'youtube_url': 'https://www.youtube.com/watch?v=dQw4w9WgXcQ'
        }

        success, response = self.run_test(
            "Create Post",
            "POST",
            "posts",
            200,
            data=data,
            files=files,
            headers={'Authorization': f'Bearer {self.admin_token}'}
        )
        
        if success and 'id' in response:
            self.test_post_id = response['id']
            return True
        return False

    def test_get_posts(self):
        """Test getting posts"""
        success, response = self.run_test(
            "Get Posts",
            "GET",
            "posts",
            200
        )
        return success

    def test_get_posts_with_filters(self):
        """Test getting posts with search and filters"""
        # Test search
        success1, _ = self.run_test(
            "Get Posts with Search",
            "GET",
            "posts",
            200,
            data={'search': 'test'}
        )
        
        # Test sorting
        success2, _ = self.run_test(
            "Get Posts Sorted by Downloads",
            "GET",
            "posts",
            200,
            data={'sort_by': 'downloads'}
        )
        
        return success1 and success2

    def test_get_single_post(self):
        """Test getting a single post"""
        if not self.test_post_id:
            self.log_result("Get Single Post", False, "No test post ID available")
            return False
        
        success, response = self.run_test(
            "Get Single Post",
            "GET",
            f"posts/{self.test_post_id}",
            200
        )
        return success

    def test_update_post(self):
        """Test updating a post"""
        if not self.admin_token or not self.test_post_id:
            self.log_result("Update Post", False, "No admin token or test post ID available")
            return False

        data = {
            'title': 'Updated Test Post',
            'description': 'This is an updated test post description'
        }

        success, response = self.run_test(
            "Update Post",
            "PUT",
            f"posts/{self.test_post_id}",
            200,
            data=data,
            headers={'Authorization': f'Bearer {self.admin_token}'}
        )
        return success

    def test_increment_view(self):
        """Test incrementing post view count"""
        if not self.test_post_id:
            self.log_result("Increment View", False, "No test post ID available")
            return False
        
        success, response = self.run_test(
            "Increment View",
            "POST",
            f"posts/{self.test_post_id}/view",
            200
        )
        return success

    def test_increment_download(self):
        """Test incrementing post download count"""
        if not self.test_post_id:
            self.log_result("Increment Download", False, "No test post ID available")
            return False
        
        success, response = self.run_test(
            "Increment Download",
            "POST",
            f"posts/{self.test_post_id}/download",
            200
        )
        return success

    def test_toggle_favorite(self):
        """Test toggling favorite"""
        if not self.user_token or not self.test_post_id:
            self.log_result("Toggle Favorite", False, "No user token or test post ID available")
            return False
        
        success, response = self.run_test(
            "Toggle Favorite",
            "POST",
            f"posts/{self.test_post_id}/favorite",
            200,
            headers={'Authorization': f'Bearer {self.user_token}'}
        )
        return success

    def test_get_favorites(self):
        """Test getting user favorites"""
        if not self.user_token:
            self.log_result("Get Favorites", False, "No user token available")
            return False
        
        success, response = self.run_test(
            "Get Favorites",
            "GET",
            "users/me/favorites",
            200,
            headers={'Authorization': f'Bearer {self.user_token}'}
        )
        return success

    def test_create_comment(self):
        """Test creating a comment"""
        if not self.user_token or not self.test_post_id:
            self.log_result("Create Comment", False, "No user token or test post ID available")
            return False
        
        success, response = self.run_test(
            "Create Comment",
            "POST",
            f"posts/{self.test_post_id}/comments",
            200,
            data={"content": "This is a test comment"},
            headers={'Authorization': f'Bearer {self.user_token}'}
        )
        
        if success and 'id' in response:
            self.test_comment_id = response['id']
            return True
        return False

    def test_create_reply(self):
        """Test creating a reply to a comment"""
        if not self.user_token or not self.test_post_id or not self.test_comment_id:
            self.log_result("Create Reply", False, "Missing required tokens or IDs")
            return False
        
        success, response = self.run_test(
            "Create Reply",
            "POST",
            f"posts/{self.test_post_id}/comments",
            200,
            data={
                "content": "This is a test reply",
                "parent_comment_id": self.test_comment_id
            },
            headers={'Authorization': f'Bearer {self.user_token}'}
        )
        return success

    def test_get_comments(self):
        """Test getting post comments"""
        if not self.test_post_id:
            self.log_result("Get Comments", False, "No test post ID available")
            return False
        
        success, response = self.run_test(
            "Get Comments",
            "GET",
            f"posts/{self.test_post_id}/comments",
            200
        )
        return success

    def test_get_categories(self):
        """Test getting categories"""
        success, response = self.run_test(
            "Get Categories",
            "GET",
            "categories",
            200
        )
        return success

    def test_delete_post(self):
        """Test deleting a post (cleanup)"""
        if not self.admin_token or not self.test_post_id:
            self.log_result("Delete Post", False, "No admin token or test post ID available")
            return False
        
        success, response = self.run_test(
            "Delete Post",
            "DELETE",
            f"posts/{self.test_post_id}",
            200,
            headers={'Authorization': f'Bearer {self.admin_token}'}
        )
        return success

    def run_all_tests(self):
        """Run all tests in sequence"""
        print("🚀 Starting Comprehensive API Testing...")
        print("=" * 60)
        
        # Authentication tests
        print("\n📝 Testing Authentication...")
        self.test_admin_login()
        self.test_user_registration()
        self.test_user_login()
        self.test_get_me()
        
        # Post management tests
        print("\n📄 Testing Post Management...")
        self.test_create_post()
        self.test_get_posts()
        self.test_get_posts_with_filters()
        self.test_get_single_post()
        self.test_update_post()
        
        # Post interaction tests
        print("\n💫 Testing Post Interactions...")
        self.test_increment_view()
        self.test_increment_download()
        self.test_toggle_favorite()
        self.test_get_favorites()
        
        # Comment system tests
        print("\n💬 Testing Comment System...")
        self.test_create_comment()
        self.test_create_reply()
        self.test_get_comments()
        
        # Utility tests
        print("\n🏷️ Testing Utilities...")
        self.test_get_categories()
        
        # Cleanup
        print("\n🧹 Cleanup...")
        self.test_delete_post()
        
        # Print results
        print("\n" + "=" * 60)
        print(f"📊 Test Results: {self.tests_passed}/{self.tests_run} tests passed")
        
        if self.failed_tests:
            print("\n❌ Failed Tests:")
            for failed in self.failed_tests:
                print(f"  - {failed['test']}: {failed['error']}")
        
        return self.tests_passed, self.tests_run, self.failed_tests

def main():
    tester = ComprehensiveAPITester()
    passed, total, failed = tester.run_all_tests()
    
    # Return appropriate exit code
    return 0 if passed == total else 1

if __name__ == "__main__":
    sys.exit(main())