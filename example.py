"""
Simple example demonstrating Azure Service Bus with Kerberos authentication.
"""

import os
import sys
from datetime import datetime
from main import AzureServiceBusKerberosClient

def example_send_receive():
    """Example showing how to send and receive messages."""
    
    print("=== Azure Service Bus Kerberos Example ===\n")
    
    try:
        # Initialize the client
        print("1. Initializing Service Bus client...")
        client = AzureServiceBusKerberosClient()
        
        # Get queue name
        queue_name = os.getenv('AZURE_SERVICEBUS_QUEUE_NAME', 'example-queue')
        print(f"   Using queue: {queue_name}")
        
        # Send a test message
        print("\n2. Sending test message...")
        test_message = f"Test message sent at {datetime.now().isoformat()}"
        client.send_message(
            queue_name=queue_name,
            message=test_message,
            properties={
                "source": "example_script",
                "message_type": "test",
                "timestamp": datetime.utcnow().isoformat()
            }
        )
        print("   ✓ Message sent successfully")
        
        # Send batch messages
        print("\n3. Sending batch messages...")
        batch_messages = [
            "Batch message 1: Hello",
            "Batch message 2: World", 
            "Batch message 3: From Kerberos!"
        ]
        client.send_messages_batch(
            queue_name=queue_name,
            messages=batch_messages,
            properties={"batch_id": f"example_batch_{int(datetime.now().timestamp())}"}
        )
        print(f"   ✓ Sent {len(batch_messages)} messages in batch")
        
        # Receive messages
        print("\n4. Receiving messages...")
        received_messages = client.receive_messages(
            queue_name=queue_name,
            max_messages=10,
            max_wait_time=10
        )
        
        if received_messages:
            print(f"   ✓ Received {len(received_messages)} messages:")
            for i, msg in enumerate(received_messages, 1):
                print(f"      Message {i}:")
                print(f"        Body: {msg['body']}")
                print(f"        ID: {msg['message_id']}")
                print(f"        Enqueued: {msg['enqueued_time']}")
                if msg['properties']:
                    print(f"        Properties: {msg['properties']}")
                print()
        else:
            print("   No messages received")
        
        # Cleanup
        print("5. Cleaning up...")
        client.close()
        print("   ✓ Client closed successfully")
        
        print("\n=== Example completed successfully! ===")
        
    except Exception as e:
        print(f"\n❌ Example failed: {str(e)}")
        print("\nTroubleshooting tips:")
        print("1. Check your .env file configuration")
        print("2. Verify your Azure Service Bus namespace and queue exist")
        print("3. Ensure your Kerberos authentication is working")
        print("4. Check the token exchange service is accessible")
        return False
    
    return True

def check_configuration():
    """Check if required configuration is present."""
    
    print("=== Configuration Check ===\n")
    
    required_vars = [
        'AZURE_SERVICEBUS_NAMESPACE',
        'AZURE_TENANT_ID', 
        'AZURE_CLIENT_ID',
        'TOKEN_EXCHANGE_ENDPOINT'
    ]
    
    missing_vars = []
    for var in required_vars:
        value = os.getenv(var)
        if value:
            # Mask sensitive values for display
            if 'TOKEN' in var or 'ID' in var:
                display_value = f"{value[:8]}..." if len(value) > 8 else "***"
            else:
                display_value = value
            print(f"✓ {var}: {display_value}")
        else:
            print(f"❌ {var}: Not set")
            missing_vars.append(var)
    
    optional_vars = [
        'AZURE_SERVICEBUS_QUEUE_NAME',
        'KERBEROS_SERVICE_PRINCIPAL',
        'KERBEROS_REALM',
        'LOG_LEVEL'
    ]
    
    print("\nOptional configuration:")
    for var in optional_vars:
        value = os.getenv(var)
        if value:
            print(f"✓ {var}: {value}")
        else:
            print(f"- {var}: Using default")
    
    if missing_vars:
        print(f"\n❌ Missing required configuration: {', '.join(missing_vars)}")
        print("Please update your .env file with the required values.")
        return False
    else:
        print("\n✓ All required configuration is present!")
        return True

if __name__ == "__main__":
    print("Azure Service Bus Kerberos Integration Example\n")
    
    # Check configuration first
    if not check_configuration():
        sys.exit(1)
    
    print()
    
    # Run the example
    if example_send_receive():
        sys.exit(0)
    else:
        sys.exit(1)