"""
Unit tests for Azure Service Bus Kerberos Token Exchange library.
"""

import unittest
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime, timedelta
import os

# Import our modules
from main import KerberosTokenCredential, TokenInfo, AzureServiceBusKerberosClient


class TestTokenInfo(unittest.TestCase):
    """Test the TokenInfo dataclass."""
    
    def test_token_info_creation(self):
        """Test TokenInfo object creation."""
        expires_on = datetime.utcnow() + timedelta(hours=1)
        token = TokenInfo(
            access_token="test_token",
            expires_on=expires_on
        )
        
        self.assertEqual(token.access_token, "test_token")
        self.assertEqual(token.expires_on, expires_on)
        self.assertEqual(token.token_type, "Bearer")
        self.assertFalse(token.is_expired)
    
    def test_token_expiry_check(self):
        """Test token expiry detection."""
        # Expired token
        past_time = datetime.utcnow() - timedelta(hours=1)
        expired_token = TokenInfo("token", past_time)
        self.assertTrue(expired_token.is_expired)
        
        # Valid token (but close to expiry - within 5 minute buffer)
        near_expiry = datetime.utcnow() + timedelta(minutes=3)
        near_expired_token = TokenInfo("token", near_expiry)
        self.assertTrue(near_expired_token.is_expired)  # Should be True due to 5-min buffer
        
        # Valid token
        future_time = datetime.utcnow() + timedelta(hours=1)
        valid_token = TokenInfo("token", future_time)
        self.assertFalse(valid_token.is_expired)


class TestKerberosTokenCredential(unittest.TestCase):
    """Test the KerberosTokenCredential class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.credential = KerberosTokenCredential(
            tenant_id="test-tenant",
            client_id="test-client",
            token_exchange_endpoint="https://example.com/token"
        )
    
    @patch('main.requests.post')
    @patch.object(KerberosTokenCredential, '_get_kerberos_token')
    def test_successful_token_exchange(self, mock_get_kerberos, mock_post):
        """Test successful token exchange."""
        # Mock Kerberos token
        mock_get_kerberos.return_value = "kerberos_token"
        
        # Mock HTTP response
        mock_response = Mock()
        mock_response.json.return_value = {
            'access_token': 'azure_access_token',
            'expires_in': 3600,
            'token_type': 'Bearer'
        }
        mock_response.raise_for_status.return_value = None
        mock_post.return_value = mock_response
        
        # Test token retrieval
        token = self.credential.get_token()
        
        self.assertEqual(token.token, 'azure_access_token')
        self.assertIsInstance(token.expires_on, int)
        
        # Verify the HTTP call was made correctly
        mock_post.assert_called_once()
        call_args = mock_post.call_args
        self.assertEqual(call_args[0][0], "https://example.com/token")
        self.assertIn('subject_token', call_args[1]['data'])
    
    @patch.object(KerberosTokenCredential, '_get_kerberos_token')
    def test_cached_token_usage(self, mock_get_kerberos):
        """Test that cached tokens are reused."""
        # Set up a cached token
        future_time = datetime.utcnow() + timedelta(hours=1)
        self.credential._cached_token = TokenInfo(
            access_token="cached_token",
            expires_on=future_time
        )
        
        # Get token (should use cache)
        token = self.credential.get_token()
        
        self.assertEqual(token.token, "cached_token")
        # Kerberos token should not be requested
        mock_get_kerberos.assert_not_called()
    
    @patch('main.os.getenv')
    def test_kerberos_token_from_env(self, mock_getenv):
        """Test Kerberos token retrieval from environment."""
        mock_getenv.return_value = "test_kerberos_token"
        
        token = self.credential._get_kerberos_token()
        self.assertEqual(token, "test_kerberos_token")
        mock_getenv.assert_called_with('KERBEROS_TOKEN')
    
    @patch('main.os.getenv')
    def test_kerberos_token_missing(self, mock_getenv):
        """Test error when Kerberos token is missing."""
        mock_getenv.return_value = None
        
        with self.assertRaises(Exception) as context:
            self.credential._get_kerberos_token()
        
        self.assertIn("No Kerberos token available", str(context.exception))


class TestAzureServiceBusKerberosClient(unittest.TestCase):
    """Test the AzureServiceBusKerberosClient class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.config_env = {
            'AZURE_SERVICEBUS_NAMESPACE': 'test-namespace.servicebus.windows.net',
            'AZURE_TENANT_ID': 'test-tenant',
            'AZURE_CLIENT_ID': 'test-client',
            'TOKEN_EXCHANGE_ENDPOINT': 'https://example.com/token'
        }
    
    @patch('main.ServiceBusClient')
    @patch('main.os.getenv')
    def test_client_initialization(self, mock_getenv, mock_sb_client):
        """Test client initialization with environment variables."""
        # Mock environment variables
        mock_getenv.side_effect = lambda key: self.config_env.get(key)
        
        # Initialize client
        client = AzureServiceBusKerberosClient()
        
        # Verify configuration
        self.assertEqual(client.namespace, 'test-namespace.servicebus.windows.net')
        self.assertEqual(client.tenant_id, 'test-tenant')
        self.assertEqual(client.client_id, 'test-client')
        self.assertEqual(client.token_exchange_endpoint, 'https://example.com/token')
        
        # Verify ServiceBusClient was initialized
        mock_sb_client.assert_called_once()
    
    @patch('main.os.getenv')
    def test_missing_configuration(self, mock_getenv):
        """Test error when required configuration is missing."""
        mock_getenv.return_value = None
        
        with self.assertRaises(ValueError) as context:
            AzureServiceBusKerberosClient()
        
        self.assertIn("Missing required configuration", str(context.exception))
    
    @patch('main.ServiceBusClient')
    @patch('main.os.getenv')
    def test_send_message(self, mock_getenv, mock_sb_client):
        """Test sending a single message."""
        # Mock environment variables
        mock_getenv.side_effect = lambda key: self.config_env.get(key)
        
        # Mock Service Bus client and sender
        mock_sender = Mock()
        mock_sb_client.return_value.get_queue_sender.return_value.__enter__.return_value = mock_sender
        
        # Initialize client and send message
        client = AzureServiceBusKerberosClient()
        client.send_message("test-queue", "test message", {"key": "value"})
        
        # Verify sender was called
        mock_sender.send_messages.assert_called_once()
        sent_message = mock_sender.send_messages.call_args[0][0]
        self.assertEqual(str(sent_message), "test message")
    
    @patch('main.ServiceBusClient')
    @patch('main.os.getenv')
    def test_receive_messages(self, mock_getenv, mock_sb_client):
        """Test receiving messages."""
        # Mock environment variables
        mock_getenv.side_effect = lambda key: self.config_env.get(key)
        
        # Mock Service Bus client and receiver
        mock_receiver = Mock()
        mock_message = Mock()
        mock_message.message_id = "test-id"
        mock_message.content_type = "text/plain"
        mock_message.correlation_id = "corr-id"
        mock_message.application_properties = {"key": "value"}
        mock_message.enqueued_time_utc = datetime.utcnow()
        mock_message.__str__ = Mock(return_value="test message body")
        
        mock_receiver.receive_messages.return_value = [mock_message]
        mock_sb_client.return_value.get_queue_receiver.return_value.__enter__.return_value = mock_receiver
        
        # Initialize client and receive messages
        client = AzureServiceBusKerberosClient()
        messages = client.receive_messages("test-queue", max_messages=1)
        
        # Verify results
        self.assertEqual(len(messages), 1)
        self.assertEqual(messages[0]['body'], "test message body")
        self.assertEqual(messages[0]['message_id'], "test-id")
        self.assertEqual(messages[0]['properties'], {"key": "value"})
        
        # Verify message was completed
        mock_receiver.complete_message.assert_called_once_with(mock_message)


class TestIntegration(unittest.TestCase):
    """Integration tests (require actual configuration)."""
    
    def setUp(self):
        """Check if integration tests can run."""
        required_env_vars = [
            'AZURE_SERVICEBUS_NAMESPACE',
            'AZURE_TENANT_ID',
            'AZURE_CLIENT_ID',
            'TOKEN_EXCHANGE_ENDPOINT'
        ]
        
        self.can_run_integration = all(
            os.getenv(var) and not os.getenv(var).startswith('your-') 
            for var in required_env_vars
        )
        
        if not self.can_run_integration:
            self.skipTest("Integration tests require real configuration in .env file")
    
    def test_client_initialization_integration(self):
        """Test actual client initialization with real config."""
        if not self.can_run_integration:
            return
        
        try:
            client = AzureServiceBusKerberosClient()
            self.assertIsNotNone(client.client)
            self.assertIsNotNone(client.credential)
            client.close()
        except Exception as e:
            self.fail(f"Client initialization failed: {e}")


def run_tests():
    """Run all tests."""
    # Create test suite
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # Add test classes
    test_classes = [
        TestTokenInfo,
        TestKerberosTokenCredential,
        TestAzureServiceBusKerberosClient,
        TestIntegration
    ]
    
    for test_class in test_classes:
        tests = loader.loadTestsFromTestCase(test_class)
        suite.addTests(tests)
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    return result.wasSuccessful()


if __name__ == '__main__':
    success = run_tests()
    exit(0 if success else 1)