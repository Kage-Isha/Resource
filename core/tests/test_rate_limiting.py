"""
Django unit tests for rate limiting functionality
Tests spam prevention and rate limit enforcement
"""
from django.test import TestCase, RequestFactory
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.http import JsonResponse
from core.rate_limiting import RateLimiter, rate_limit, RATE_LIMITS
import time

User = get_user_model()


class RateLimiterTestCase(TestCase):
    """Test RateLimiter class"""
    
    def setUp(self):
        """Set up test data"""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@test.com',
            password='testpass123'
        )
        # Clear cache before each test
        cache.clear()
    
    def tearDown(self):
        """Clean up after tests"""
        cache.clear()
    
    def test_get_cache_key(self):
        """Test cache key generation"""
        key = RateLimiter.get_cache_key(self.user.id, 'create_report')
        expected = f"rate_limit:create_report:{self.user.id}"
        self.assertEqual(key, expected)
    
    def test_first_request_not_limited(self):
        """Test that first request is not rate limited"""
        is_limited, remaining = RateLimiter.is_rate_limited(
            self.user.id, 'create_report', max_requests=10, time_window=3600
        )
        
        self.assertFalse(is_limited)
        self.assertEqual(remaining, 9)
    
    def test_rate_limit_enforcement(self):
        """Test that rate limit is enforced after max requests"""
        max_requests = 5
        
        # Make max_requests requests
        for i in range(max_requests):
            is_limited, remaining = RateLimiter.is_rate_limited(
                self.user.id, 'test_action', max_requests=max_requests, time_window=3600
            )
            self.assertFalse(is_limited)
        
        # Next request should be limited
        is_limited, remaining = RateLimiter.is_rate_limited(
            self.user.id, 'test_action', max_requests=max_requests, time_window=3600
        )
        
        self.assertTrue(is_limited)
        self.assertEqual(remaining, 0)
    
    def test_remaining_requests_decrement(self):
        """Test that remaining requests decrement correctly"""
        max_requests = 10
        
        # First request
        is_limited, remaining = RateLimiter.is_rate_limited(
            self.user.id, 'test_action', max_requests=max_requests, time_window=3600
        )
        self.assertEqual(remaining, 9)
        
        # Second request
        is_limited, remaining = RateLimiter.is_rate_limited(
            self.user.id, 'test_action', max_requests=max_requests, time_window=3600
        )
        self.assertEqual(remaining, 8)
        
        # Third request
        is_limited, remaining = RateLimiter.is_rate_limited(
            self.user.id, 'test_action', max_requests=max_requests, time_window=3600
        )
        self.assertEqual(remaining, 7)
    
    def test_rate_limit_reset_after_window(self):
        """Test that rate limit resets after time window expires"""
        max_requests = 3
        time_window = 1  # 1 second
        
        # Make max requests
        for i in range(max_requests):
            RateLimiter.is_rate_limited(
                self.user.id, 'test_action', max_requests=max_requests, time_window=time_window
            )
        
        # Should be limited
        is_limited, _ = RateLimiter.is_rate_limited(
            self.user.id, 'test_action', max_requests=max_requests, time_window=time_window
        )
        self.assertTrue(is_limited)
        
        # Wait for time window to expire
        time.sleep(time_window + 0.1)
        
        # Should not be limited anymore
        is_limited, remaining = RateLimiter.is_rate_limited(
            self.user.id, 'test_action', max_requests=max_requests, time_window=time_window
        )
        self.assertFalse(is_limited)
        self.assertEqual(remaining, max_requests - 1)
    
    def test_get_reset_time(self):
        """Test getting time until rate limit resets"""
        time_window = 3600
        
        # Make a request
        RateLimiter.is_rate_limited(
            self.user.id, 'test_action', max_requests=10, time_window=time_window
        )
        
        # Get reset time
        reset_time = RateLimiter.get_reset_time(self.user.id, 'test_action')
        
        # Should be close to time_window
        self.assertGreater(reset_time, 0)
        self.assertLessEqual(reset_time, time_window)
    
    def test_get_reset_time_no_requests(self):
        """Test reset time when no requests have been made"""
        reset_time = RateLimiter.get_reset_time(self.user.id, 'test_action')
        self.assertEqual(reset_time, 0)
    
    def test_different_actions_separate_limits(self):
        """Test that different actions have separate rate limits"""
        max_requests = 5
        
        # Make requests for action1
        for i in range(max_requests):
            RateLimiter.is_rate_limited(
                self.user.id, 'action1', max_requests=max_requests, time_window=3600
            )
        
        # action1 should be limited
        is_limited, _ = RateLimiter.is_rate_limited(
            self.user.id, 'action1', max_requests=max_requests, time_window=3600
        )
        self.assertTrue(is_limited)
        
        # action2 should not be limited
        is_limited, remaining = RateLimiter.is_rate_limited(
            self.user.id, 'action2', max_requests=max_requests, time_window=3600
        )
        self.assertFalse(is_limited)
        self.assertEqual(remaining, max_requests - 1)
    
    def test_different_users_separate_limits(self):
        """Test that different users have separate rate limits"""
        user2 = User.objects.create_user(
            username='testuser2',
            email='test2@test.com',
            password='testpass123'
        )
        
        max_requests = 5
        
        # Make requests for user1
        for i in range(max_requests):
            RateLimiter.is_rate_limited(
                self.user.id, 'test_action', max_requests=max_requests, time_window=3600
            )
        
        # user1 should be limited
        is_limited, _ = RateLimiter.is_rate_limited(
            self.user.id, 'test_action', max_requests=max_requests, time_window=3600
        )
        self.assertTrue(is_limited)
        
        # user2 should not be limited
        is_limited, remaining = RateLimiter.is_rate_limited(
            user2.id, 'test_action', max_requests=max_requests, time_window=3600
        )
        self.assertFalse(is_limited)
        self.assertEqual(remaining, max_requests - 1)


class RateLimitDecoratorTestCase(TestCase):
    """Test rate_limit decorator"""
    
    def setUp(self):
        """Set up test data"""
        self.factory = RequestFactory()
        self.user = User.objects.create_user(
            username='testuser',
            email='test@test.com',
            password='testpass123'
        )
        cache.clear()
    
    def tearDown(self):
        """Clean up after tests"""
        cache.clear()
    
    def test_decorator_allows_unauthenticated_requests(self):
        """Test that decorator allows unauthenticated requests"""
        @rate_limit(max_requests=5, time_window=3600, action='test')
        def test_view(request):
            return JsonResponse({'success': True})
        
        request = self.factory.get('/')
        from django.contrib.auth.models import AnonymousUser
        request.user = AnonymousUser()
        
        response = test_view(request)
        self.assertEqual(response.status_code, 200)
    
    def test_decorator_enforces_rate_limit(self):
        """Test that decorator enforces rate limits"""
        @rate_limit(max_requests=3, time_window=3600, action='test')
        def test_view(request):
            return JsonResponse({'success': True})
        
        request = self.factory.get('/')
        request.user = self.user
        
        # Make 3 successful requests
        for i in range(3):
            response = test_view(request)
            self.assertEqual(response.status_code, 200)
        
        # 4th request should be rate limited
        response = test_view(request)
        self.assertEqual(response.status_code, 429)
        
        import json
        data = json.loads(response.content)
        self.assertIn('error', data)
        self.assertIn('Rate limit exceeded', data['error'])
    
    def test_decorator_adds_rate_limit_headers(self):
        """Test that decorator adds rate limit headers"""
        @rate_limit(max_requests=10, time_window=3600, action='test')
        def test_view(request):
            response = JsonResponse({'success': True})
            return response
        
        request = self.factory.get('/')
        request.user = self.user
        
        response = test_view(request)
        
        self.assertIn('X-RateLimit-Limit', response.headers)
        self.assertIn('X-RateLimit-Remaining', response.headers)
        self.assertIn('X-RateLimit-Reset', response.headers)
        
        self.assertEqual(response.headers['X-RateLimit-Limit'], '10')
        self.assertEqual(response.headers['X-RateLimit-Remaining'], '9')
    
    def test_decorator_returns_retry_after(self):
        """Test that rate limited response includes retry_after"""
        @rate_limit(max_requests=2, time_window=3600, action='test')
        def test_view(request):
            return JsonResponse({'success': True})
        
        request = self.factory.get('/')
        request.user = self.user
        
        # Exhaust rate limit
        for i in range(2):
            test_view(request)
        
        # Get rate limited response
        response = test_view(request)
        import json
        data = json.loads(response.content)
        
        self.assertIn('retry_after', data)
        self.assertGreater(data['retry_after'], 0)


class RateLimitConfigTestCase(TestCase):
    """Test rate limit configurations"""
    
    def test_rate_limit_configs_exist(self):
        """Test that rate limit configurations are defined"""
        self.assertIn('create_report', RATE_LIMITS)
        self.assertIn('create_post', RATE_LIMITS)
        self.assertIn('send_message', RATE_LIMITS)
        self.assertIn('follow_user', RATE_LIMITS)
    
    def test_create_report_limit(self):
        """Test create_report rate limit configuration"""
        config = RATE_LIMITS['create_report']
        self.assertEqual(config['max_requests'], 10)
        self.assertEqual(config['time_window'], 3600)
    
    def test_create_post_limit(self):
        """Test create_post rate limit configuration"""
        config = RATE_LIMITS['create_post']
        self.assertEqual(config['max_requests'], 50)
        self.assertEqual(config['time_window'], 3600)
    
    def test_send_message_limit(self):
        """Test send_message rate limit configuration"""
        config = RATE_LIMITS['send_message']
        self.assertEqual(config['max_requests'], 100)
        self.assertEqual(config['time_window'], 3600)
    
    def test_follow_user_limit(self):
        """Test follow_user rate limit configuration"""
        config = RATE_LIMITS['follow_user']
        self.assertEqual(config['max_requests'], 50)
        self.assertEqual(config['time_window'], 3600)
