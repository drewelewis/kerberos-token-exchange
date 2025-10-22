"""
Azure Service Bus Library with Kerberos Token Exchange
======================================================

This library provides a secure way to connect to Azure Service Bus using 
Kerberos authentication that is exchanged for Azure AD tokens.

Features:
- Custom TokenCredential implementation for Kerberos-to-Azure token exchange
- Automatic token refresh and caching
- Comprehensive error handling and retry logic
- Secure credential management
- Service Bus message sending and receiving capabilities

Author: GitHub Copilot
Date: October 2025
"""

import asyncio
import logging
import os
import time
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from dataclasses import dataclass

import requests
from azure.core.credentials import TokenCredential, AccessToken
from azure.core.exceptions import AzureError, ClientAuthenticationError
from azure.servicebus import ServiceBusClient, ServiceBusMessage, ServiceBusReceiver
from azure.servicebus.exceptions import ServiceBusError
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=getattr(logging, os.getenv('LOG_LEVEL', 'INFO')),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@dataclass
class TokenInfo:
    """Container for token information with expiry tracking."""
    access_token: str
    expires_on: datetime
    token_type: str = "Bearer"
    
    @property
    def is_expired(self) -> bool:
        """Check if token is expired with 5-minute buffer for safety."""
        return datetime.utcnow() >= (self.expires_on - timedelta(minutes=5))


class KerberosTokenCredential(TokenCredential):
    """
    Custom TokenCredential implementation that exchanges Kerberos tokens
    for Azure AD access tokens to authenticate with Azure Service Bus.
    
    This implementation follows Azure SDK best practices:
    - Implements proper token caching
    - Handles token refresh automatically
    - Includes comprehensive error handling
    - Uses exponential backoff for retries
    """
    
    def __init__(
        self,
        tenant_id: str,
        client_id: str,
        token_exchange_endpoint: str,
        scope: str = "https://servicebus.azure.net/.default"
    ):
        """
        Initialize the Kerberos token credential.
        
        Args:
            tenant_id: Azure AD tenant ID
            client_id: Azure AD application (client) ID
            token_exchange_endpoint: URL for the token exchange service
            scope: Azure resource scope for the token
        """
        self._tenant_id = tenant_id
        self._client_id = client_id
        self._token_exchange_endpoint = token_exchange_endpoint
        self._scope = scope
        self._cached_token: Optional[TokenInfo] = None
        self._lock = asyncio.Lock()
        
        logger.info(f"Initialized KerberosTokenCredential for tenant: {tenant_id}")
    
    def get_token(self, *scopes: str, **kwargs) -> AccessToken:
        """
        Synchronous token retrieval method required by TokenCredential interface.
        
        Args:
            scopes: Token scopes (will use default scope if not provided)
            
        Returns:
            AccessToken object with token and expiry timestamp
            
        Raises:
            ClientAuthenticationError: If token exchange fails
        """
        try:
            # Use provided scopes or fall back to default
            target_scope = scopes[0] if scopes else self._scope
            
            # Check if we have a valid cached token
            if self._cached_token and not self._cached_token.is_expired:
                logger.debug("Using cached token")
                return AccessToken(
                    self._cached_token.access_token,
                    int(self._cached_token.expires_on.timestamp())
                )
            
            # Exchange Kerberos token for Azure AD token
            token_info = self._exchange_kerberos_token(target_scope)
            self._cached_token = token_info
            
            logger.info("Successfully obtained new Azure AD token")
            return AccessToken(
                token_info.access_token,
                int(token_info.expires_on.timestamp())
            )
            
        except Exception as e:
            logger.error(f"Failed to get token: {str(e)}")
            raise ClientAuthenticationError(f"Token exchange failed: {str(e)}")
    
    def _exchange_kerberos_token(self, scope: str) -> TokenInfo:
        """
        Exchange Kerberos token for Azure AD access token.
        
        Args:
            scope: The scope for the requested token
            
        Returns:
            TokenInfo object containing the access token and expiry
            
        Raises:
            Exception: If token exchange fails after retries
        """
        max_retries = 3
        base_delay = 1  # seconds
        
        for attempt in range(max_retries):
            try:
                # Get Kerberos token (this would integrate with your Kerberos implementation)
                kerberos_token = self._get_kerberos_token()
                
                # Prepare token exchange request
                payload = {
                    "grant_type": "urn:ietf:params:oauth:grant-type:token-exchange",
                    "client_id": self._client_id,
                    "scope": scope,
                    "subject_token": kerberos_token,
                    "subject_token_type": "urn:ietf:params:oauth:token-type:access_token",
                    "requested_token_type": "urn:ietf:params:oauth:token-type:access_token"
                }
                
                headers = {
                    "Content-Type": "application/x-www-form-urlencoded",
                    "Accept": "application/json"
                }
                
                # Make token exchange request with timeout
                response = requests.post(
                    self._token_exchange_endpoint,
                    data=payload,
                    headers=headers,
                    timeout=30
                )
                
                response.raise_for_status()
                token_data = response.json()
                
                # Calculate expiry time
                expires_in = token_data.get('expires_in', 3600)  # Default 1 hour
                expires_on = datetime.utcnow() + timedelta(seconds=expires_in)
                
                return TokenInfo(
                    access_token=token_data['access_token'],
                    expires_on=expires_on,
                    token_type=token_data.get('token_type', 'Bearer')
                )
                
            except requests.RequestException as e:
                logger.warning(f"Token exchange attempt {attempt + 1} failed: {str(e)}")
                if attempt == max_retries - 1:
                    raise Exception(f"Token exchange failed after {max_retries} attempts: {str(e)}")
                
                # Exponential backoff
                delay = base_delay * (2 ** attempt)
                time.sleep(delay)
    
    def _get_kerberos_token(self) -> str:
        """
        Get Kerberos token from the local system.
        
        This is a placeholder implementation. In a real scenario, you would:
        1. Use a library like python-gssapi to get Kerberos tickets
        2. Extract the ticket from the credential cache
        3. Format it appropriately for the token exchange
        
        Returns:
            Base64-encoded Kerberos token
            
        Raises:
            Exception: If Kerberos token cannot be obtained
        """
        # Placeholder implementation - replace with actual Kerberos integration
        # You might use libraries like:
        # - python-gssapi
        # - pykerberos
        # - requests-kerberos
        
        try:
            # Example: Get token from environment or credential cache
            # This is where you'd implement actual Kerberos token retrieval
            kerberos_token = os.getenv('KERBEROS_TOKEN')
            if not kerberos_token:
                raise Exception("No Kerberos token available. Please authenticate first.")
            
            return kerberos_token
            
        except Exception as e:
            logger.error(f"Failed to get Kerberos token: {str(e)}")
            raise


class AzureServiceBusKerberosClient:
    """
    Azure Service Bus client that uses Kerberos authentication.
    
    This client wraps the Azure Service Bus SDK and provides a simple interface
    for sending and receiving messages using Kerberos-based authentication.
    """
    
    def __init__(
        self,
        namespace: Optional[str] = None,
        tenant_id: Optional[str] = None,
        client_id: Optional[str] = None,
        token_exchange_endpoint: Optional[str] = None
    ):
        """
        Initialize the Service Bus client with Kerberos authentication.
        
        Args:
            namespace: Service Bus namespace (e.g., 'mybus.servicebus.windows.net')
            tenant_id: Azure AD tenant ID
            client_id: Azure AD application ID
            token_exchange_endpoint: Token exchange service endpoint
        """
        # Load configuration from environment if not provided
        self.namespace = namespace or os.getenv('AZURE_SERVICEBUS_NAMESPACE')
        self.tenant_id = tenant_id or os.getenv('AZURE_TENANT_ID')
        self.client_id = client_id or os.getenv('AZURE_CLIENT_ID')
        self.token_exchange_endpoint = token_exchange_endpoint or os.getenv('TOKEN_EXCHANGE_ENDPOINT')
        
        # Validate required configuration
        if not all([self.namespace, self.tenant_id, self.client_id, self.token_exchange_endpoint]):
            raise ValueError("Missing required configuration. Check environment variables.")
        
        # Initialize custom credential
        self.credential = KerberosTokenCredential(
            tenant_id=self.tenant_id,
            client_id=self.client_id,
            token_exchange_endpoint=self.token_exchange_endpoint
        )
        
        # Initialize Service Bus client
        self.client = ServiceBusClient(
            fully_qualified_namespace=self.namespace,
            credential=self.credential
        )
        
        logger.info(f"Initialized Azure Service Bus client for namespace: {self.namespace}")
    
    def send_message(self, queue_name: str, message: str, properties: Optional[Dict[str, Any]] = None) -> None:
        """
        Send a message to a Service Bus queue.
        
        Args:
            queue_name: Name of the Service Bus queue
            message: Message content to send
            properties: Optional message properties
            
        Raises:
            ServiceBusError: If message sending fails
        """
        try:
            with self.client.get_queue_sender(queue_name) as sender:
                # Create Service Bus message
                sb_message = ServiceBusMessage(message)
                
                # Add custom properties if provided
                if properties:
                    for key, value in properties.items():
                        sb_message.application_properties[key] = value
                
                # Send message
                sender.send_messages(sb_message)
                logger.info(f"Successfully sent message to queue: {queue_name}")
                
        except ServiceBusError as e:
            logger.error(f"Failed to send message to {queue_name}: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error sending message: {str(e)}")
            raise ServiceBusError(f"Failed to send message: {str(e)}")
    
    def send_messages_batch(self, queue_name: str, messages: List[str], 
                           properties: Optional[Dict[str, Any]] = None) -> None:
        """
        Send multiple messages to a Service Bus queue in a batch.
        
        Args:
            queue_name: Name of the Service Bus queue
            messages: List of message contents to send
            properties: Optional message properties applied to all messages
            
        Raises:
            ServiceBusError: If batch sending fails
        """
        try:
            with self.client.get_queue_sender(queue_name) as sender:
                # Create batch of messages
                batch_messages = []
                for message in messages:
                    sb_message = ServiceBusMessage(message)
                    if properties:
                        for key, value in properties.items():
                            sb_message.application_properties[key] = value
                    batch_messages.append(sb_message)
                
                # Send batch
                sender.send_messages(batch_messages)
                logger.info(f"Successfully sent {len(messages)} messages to queue: {queue_name}")
                
        except ServiceBusError as e:
            logger.error(f"Failed to send batch messages to {queue_name}: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error sending batch messages: {str(e)}")
            raise ServiceBusError(f"Failed to send batch messages: {str(e)}")
    
    def receive_messages(self, queue_name: str, max_messages: int = 10, 
                        max_wait_time: int = 30) -> List[Dict[str, Any]]:
        """
        Receive messages from a Service Bus queue.
        
        Args:
            queue_name: Name of the Service Bus queue
            max_messages: Maximum number of messages to receive
            max_wait_time: Maximum time to wait for messages (seconds)
            
        Returns:
            List of message dictionaries containing body and properties
            
        Raises:
            ServiceBusError: If message receiving fails
        """
        try:
            with self.client.get_queue_receiver(queue_name) as receiver:
                # Receive messages
                messages = receiver.receive_messages(
                    max_message_count=max_messages,
                    max_wait_time=max_wait_time
                )
                
                received_messages = []
                for message in messages:
                    message_data = {
                        'body': str(message),
                        'message_id': message.message_id,
                        'content_type': message.content_type,
                        'correlation_id': message.correlation_id,
                        'properties': dict(message.application_properties),
                        'enqueued_time': message.enqueued_time_utc
                    }
                    received_messages.append(message_data)
                    
                    # Complete the message (remove from queue)
                    receiver.complete_message(message)
                
                logger.info(f"Successfully received {len(received_messages)} messages from queue: {queue_name}")
                return received_messages
                
        except ServiceBusError as e:
            logger.error(f"Failed to receive messages from {queue_name}: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error receiving messages: {str(e)}")
            raise ServiceBusError(f"Failed to receive messages: {str(e)}")
    
    def close(self) -> None:
        """Close the Service Bus client and cleanup resources."""
        try:
            self.client.close()
            logger.info("Service Bus client closed successfully")
        except Exception as e:
            logger.warning(f"Error closing Service Bus client: {str(e)}")


def main():
    """
    Example usage of the Azure Service Bus Kerberos client.
    """
    try:
        # Initialize the client
        sb_client = AzureServiceBusKerberosClient()
        
        # Get queue name from environment
        queue_name = os.getenv('AZURE_SERVICEBUS_QUEUE_NAME', 'default-queue')
        
        # Example 1: Send a single message
        print("Sending a single message...")
        sb_client.send_message(
            queue_name=queue_name,
            message="Hello from Kerberos-authenticated Service Bus!",
            properties={"source": "kerberos-client", "timestamp": datetime.utcnow().isoformat()}
        )
        
        # Example 2: Send multiple messages
        print("Sending batch messages...")
        messages = [
            "Batch message 1",
            "Batch message 2", 
            "Batch message 3"
        ]
        sb_client.send_messages_batch(
            queue_name=queue_name,
            messages=messages,
            properties={"batch_id": "batch_001"}
        )
        
        # Example 3: Receive messages
        print("Receiving messages...")
        received = sb_client.receive_messages(queue_name=queue_name, max_messages=5)
        
        for i, message in enumerate(received):
            print(f"Message {i+1}:")
            print(f"  Body: {message['body']}")
            print(f"  ID: {message['message_id']}")
            print(f"  Properties: {message['properties']}")
            print()
        
        # Cleanup
        sb_client.close()
        print("Example completed successfully!")
        
    except Exception as e:
        logger.error(f"Example failed: {str(e)}")
        raise


if __name__ == "__main__":
    main()