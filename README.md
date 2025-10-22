# Azure Service Bus with Kerberos Token Exchange

This library provides a secure way to connect to Azure Service Bus using Kerberos authentication that is exchanged for Azure AD tokens.

## Features

- **Custom TokenCredential Implementation**: Seamlessly integrates with Azure SDK
- **Automatic Token Management**: Handles token refresh and caching automatically
- **Comprehensive Error Handling**: Includes retry logic with exponential backoff
- **Secure Credential Management**: No hardcoded credentials, follows Azure best practices
- **Service Bus Operations**: Send and receive messages with full Service Bus functionality

## Prerequisites

1. **Azure Service Bus Namespace**: Set up in Azure portal
2. **Azure AD Application**: Registered with appropriate permissions
3. **Kerberos Environment**: On-premises Kerberos configuration
4. **Token Exchange Service**: Service that exchanges Kerberos tokens for Azure AD tokens

## Installation

```bash
pip install -r requirements.txt
```

## Configuration

Create a `.env` file in your project root (see `.env` file for template):

```env
# Azure Service Bus Configuration
AZURE_SERVICEBUS_NAMESPACE=your-namespace.servicebus.windows.net
AZURE_SERVICEBUS_QUEUE_NAME=your-queue-name

# Kerberos Configuration
KERBEROS_SERVICE_PRINCIPAL=your-service@domain.com
KERBEROS_REALM=YOUR.DOMAIN.COM

# Azure AD Configuration
AZURE_TENANT_ID=your-tenant-id
AZURE_CLIENT_ID=your-client-id
AZURE_SCOPE=https://servicebus.azure.net/.default

# Token Exchange Endpoint
TOKEN_EXCHANGE_ENDPOINT=https://your-token-exchange-service/api/exchange
```

## Quick Start

```python
from main import AzureServiceBusKerberosClient

# Initialize client (reads from .env file)
client = AzureServiceBusKerberosClient()

# Send a message
client.send_message(
    queue_name="my-queue",
    message="Hello, Service Bus!",
    properties={"source": "my-app"}
)

# Receive messages
messages = client.receive_messages(queue_name="my-queue", max_messages=10)
for msg in messages:
    print(f"Received: {msg['body']}")

# Cleanup
client.close()
```

## Advanced Usage

### Custom Configuration

```python
# Initialize with custom parameters
client = AzureServiceBusKerberosClient(
    namespace="custom-namespace.servicebus.windows.net",
    tenant_id="custom-tenant-id",
    client_id="custom-client-id",
    token_exchange_endpoint="https://custom-exchange-service/api/token"
)
```

### Batch Operations

```python
# Send multiple messages at once
messages = ["Message 1", "Message 2", "Message 3"]
client.send_messages_batch(
    queue_name="my-queue",
    messages=messages,
    properties={"batch_id": "batch_001"}
)
```

### Error Handling

```python
from azure.servicebus.exceptions import ServiceBusError
from azure.core.exceptions import ClientAuthenticationError

try:
    client.send_message("my-queue", "Test message")
except ClientAuthenticationError as e:
    print(f"Authentication failed: {e}")
except ServiceBusError as e:
    print(f"Service Bus error: {e}")
except Exception as e:
    print(f"Unexpected error: {e}")
```

## Architecture

### Token Flow

1. **Kerberos Authentication**: Client authenticates with on-premises Kerberos
2. **Token Exchange**: Kerberos token is exchanged for Azure AD token via custom service
3. **Service Bus Access**: Azure AD token is used to authenticate with Service Bus
4. **Automatic Refresh**: Tokens are cached and refreshed automatically

### Security Features

- **No Hardcoded Credentials**: All secrets are loaded from environment variables
- **Token Caching**: Reduces unnecessary token exchanges
- **Automatic Refresh**: Handles token expiry transparently
- **Retry Logic**: Implements exponential backoff for resilience
- **Secure Transport**: All communications use HTTPS/TLS

## Kerberos Integration

The current implementation includes a placeholder for Kerberos token retrieval. To complete the integration, you'll need to:

1. **Choose a Kerberos Library**: 
   - `python-gssapi`: Most comprehensive, requires system libraries
   - `pykerberos`: Simpler, good for basic scenarios
   - `requests-kerberos`: For HTTP-based Kerberos authentication

2. **Implement Token Retrieval**: Replace the `_get_kerberos_token()` method in `KerberosTokenCredential`

3. **Handle Kerberos-specific Errors**: Add appropriate error handling for Kerberos authentication failures

### Example Kerberos Integration

```python
import gssapi

def _get_kerberos_token(self) -> str:
    """Get Kerberos token using python-gssapi."""
    try:
        # Get service principal name
        service_name = gssapi.Name(
            f"HTTP/{self.service_principal}",
            gssapi.NameType.hostbased_service
        )
        
        # Create security context
        context = gssapi.SecurityContext(name=service_name)
        
        # Get token
        token = context.step()
        
        # Return base64-encoded token
        import base64
        return base64.b64encode(token).decode('utf-8')
        
    except gssapi.exceptions.GSSError as e:
        raise Exception(f"Kerberos authentication failed: {e}")
```

## Monitoring and Logging

The library includes comprehensive logging:

```python
import logging

# Enable debug logging
logging.getLogger('main').setLevel(logging.DEBUG)

# Or set in environment
# LOG_LEVEL=DEBUG
```

## Testing

Run the example:

```bash
python main.py
```

## Security Considerations

1. **Environment Variables**: Store sensitive configuration in environment variables
2. **Token Storage**: Tokens are only cached in memory, not persisted
3. **Network Security**: Use HTTPS for all token exchange communications
4. **Least Privilege**: Ensure Azure AD application has minimal required permissions
5. **Monitoring**: Enable logging for security auditing

## Troubleshooting

### Common Issues

1. **Authentication Errors**: Check Azure AD configuration and token exchange service
2. **Connection Timeouts**: Verify Service Bus namespace and network connectivity
3. **Permission Denied**: Ensure Azure AD application has Service Bus permissions
4. **Token Exchange Failures**: Verify Kerberos configuration and token exchange endpoint

### Debug Mode

Enable detailed logging:

```bash
export LOG_LEVEL=DEBUG
python main.py
```

## Contributing

1. Follow Azure SDK best practices
2. Include comprehensive error handling
3. Add unit tests for new features
4. Update documentation

## References

- [Azure Service Bus Python SDK](https://docs.microsoft.com/en-us/python/api/overview/azure/servicebus-readme)
- [Azure Identity Library](https://docs.microsoft.com/en-us/python/api/overview/azure/identity-readme)
- [OAuth 2.0 Token Exchange](https://tools.ietf.org/html/rfc8693)
- [Azure AD Authentication](https://docs.microsoft.com/en-us/azure/active-directory/develop/)