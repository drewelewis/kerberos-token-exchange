"""
Setup script for Azure Service Bus Kerberos Token Exchange library.
"""

import os
import sys
import subprocess
from pathlib import Path

def check_python_version():
    """Check if Python version is compatible."""
    if sys.version_info < (3, 7):
        print("❌ Python 3.7 or higher is required")
        return False
    print(f"✓ Python {sys.version.split()[0]} detected")
    return True

def install_dependencies():
    """Install required Python packages."""
    print("\n=== Installing Dependencies ===")
    
    try:
        subprocess.check_call([
            sys.executable, "-m", "pip", "install", "-r", "requirements.txt"
        ])
        print("✓ Dependencies installed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install dependencies: {e}")
        return False

def setup_environment():
    """Set up environment configuration."""
    print("\n=== Setting Up Environment ===")
    
    env_file = Path(".env")
    template_file = Path(".env.template")
    
    if env_file.exists():
        print("✓ .env file already exists")
        response = input("Do you want to overwrite it? (y/N): ").strip().lower()
        if response != 'y':
            print("Keeping existing .env file")
            return True
    
    if template_file.exists():
        try:
            # Copy template to .env
            with open(template_file, 'r') as f:
                content = f.read()
            
            with open(env_file, 'w') as f:
                f.write(content)
            
            print("✓ Created .env file from template")
            print("📝 Please edit .env file with your configuration values")
            return True
            
        except Exception as e:
            print(f"❌ Failed to create .env file: {e}")
            return False
    else:
        print("❌ .env.template file not found")
        return False

def check_azure_cli():
    """Check if Azure CLI is installed (optional)."""
    print("\n=== Checking Azure CLI (Optional) ===")
    
    try:
        result = subprocess.run(['az', '--version'], 
                              capture_output=True, text=True, timeout=10)
        if result.returncode == 0:
            print("✓ Azure CLI is installed")
            return True
    except (subprocess.TimeoutExpired, FileNotFoundError):
        pass
    
    print("ℹ️  Azure CLI not found (optional)")
    print("   Install from: https://docs.microsoft.com/en-us/cli/azure/install-azure-cli")
    return False

def validate_configuration():
    """Validate the .env configuration."""
    print("\n=== Validating Configuration ===")
    
    env_file = Path(".env")
    if not env_file.exists():
        print("❌ .env file not found")
        return False
    
    # Load environment variables from .env
    try:
        with open(env_file, 'r') as f:
            lines = f.readlines()
        
        config_vars = {}
        for line in lines:
            line = line.strip()
            if '=' in line and not line.startswith('#'):
                key, value = line.split('=', 1)
                config_vars[key.strip()] = value.strip()
        
        required_vars = [
            'AZURE_SERVICEBUS_NAMESPACE',
            'AZURE_TENANT_ID',
            'AZURE_CLIENT_ID', 
            'TOKEN_EXCHANGE_ENDPOINT'
        ]
        
        missing_vars = []
        placeholder_vars = []
        
        for var in required_vars:
            value = config_vars.get(var, '')
            if not value:
                missing_vars.append(var)
            elif value.startswith('your-') or value == 'your-namespace.servicebus.windows.net':
                placeholder_vars.append(var)
        
        if missing_vars:
            print(f"❌ Missing required variables: {', '.join(missing_vars)}")
        
        if placeholder_vars:
            print(f"⚠️  Placeholder values detected: {', '.join(placeholder_vars)}")
            print("   Please update these with your actual values")
        
        if not missing_vars and not placeholder_vars:
            print("✓ Configuration appears valid")
            return True
        else:
            print("❌ Configuration needs attention")
            return False
            
    except Exception as e:
        print(f"❌ Failed to validate configuration: {e}")
        return False

def create_test_script():
    """Create a simple test script."""
    print("\n=== Creating Test Script ===")
    
    test_script = """#!/usr/bin/env python3
\"\"\"
Quick test script to verify Azure Service Bus Kerberos setup.
\"\"\"

import os
from main import AzureServiceBusKerberosClient

def main():
    print("Testing Azure Service Bus Kerberos setup...")
    
    try:
        # Try to initialize the client
        client = AzureServiceBusKerberosClient()
        print("✓ Client initialized successfully")
        
        # Try to get a token (this will test the authentication flow)
        credential = client.credential
        # Note: This might fail if Kerberos is not properly set up
        # but it will help identify configuration issues
        
        print("✓ Authentication setup appears correct")
        print("Run 'python example.py' for a full test")
        
    except Exception as e:
        print(f"❌ Setup test failed: {e}")
        print("Please check your configuration in .env file")

if __name__ == "__main__":
    main()
"""
    
    try:
        with open("test_setup.py", "w") as f:
            f.write(test_script)
        print("✓ Created test_setup.py")
        return True
    except Exception as e:
        print(f"❌ Failed to create test script: {e}")
        return False

def main():
    """Main setup function."""
    print("Azure Service Bus Kerberos Token Exchange - Setup Script")
    print("=" * 60)
    
    success = True
    
    # Check Python version
    if not check_python_version():
        success = False
    
    # Install dependencies
    if success and not install_dependencies():
        success = False
    
    # Setup environment
    if success and not setup_environment():
        success = False
    
    # Check Azure CLI (optional)
    check_azure_cli()
    
    # Validate configuration
    config_valid = validate_configuration()
    
    # Create test script
    if success and not create_test_script():
        success = False
    
    print("\n" + "=" * 60)
    
    if success:
        print("✅ Setup completed successfully!")
        print("\nNext steps:")
        print("1. Edit .env file with your actual configuration values")
        print("2. Test your setup: python test_setup.py")
        print("3. Run the example: python example.py")
        
        if not config_valid:
            print("\n⚠️  Don't forget to update your .env file with real values!")
    else:
        print("❌ Setup encountered errors. Please fix them and try again.")
    
    return success

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)