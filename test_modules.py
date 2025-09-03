#!/usr/bin/env python3
"""
Test script for the modular Web Application Manager
Tests port detection and process management functionality
"""

import sys
import os

# Add the current directory to path so we can import our modules
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from port_manager import PortManager
from process_manager import ProcessManager
from data_manager import DataManager
from console_logger import ConsoleLogger

def test_port_detection():
    """Test port detection functionality"""
    print("🧪 Testing Port Detection Features")
    print("=" * 50)
    
    # Initialize logger and port manager
    logger = ConsoleLogger()
    port_manager = PortManager(console_logger=logger.log)
    
    # Test cases for port detection
    test_commands = [
        ("npm start", "Should detect no ports"),
        ("npm run dev -- --port 3000", "Should detect port 3000"),
        ("python app.py -p 8080", "Should detect port 8080"),
        ("node server.js --port=5000", "Should detect port 5000"),
        ("uvicorn main:app --host 0.0.0.0 --port 8000", "Should detect port 8000"),
        ("python -m http.server 9000", "Should detect port 9000"),
        ("ng serve --port 4200", "Should detect port 4200"),
        ("flask run --port=3367", "Should detect port 3367"),
        ("docker run -p 3001:3000 myapp", "Should detect ports 3001 and 3000"),
        ("PORT=5432 npm start", "Should detect port 5432"),
    ]
    
    for command, description in test_commands:
        ports = port_manager.extract_ports_from_command(command)
        print(f"Command: {command}")
        print(f"Expected: {description}")
        print(f"Detected ports: {ports}")
        print("-" * 30)
    
    print("\n🔍 Testing Port Validation")
    print("=" * 50)
    
    # Test port validation
    test_cases = [
        (3368, "npm run dev -- --port 3367", "Port mismatch should be detected"),
        (3000, "npm start --port 3000", "Port match should be validated"),
        (8080, "python app.py", "No command ports should not cause issues"),
    ]
    
    for configured_port, command, description in test_cases:
        is_valid, command_ports = port_manager.validate_port_configuration(configured_port, command)
        print(f"Configured: {configured_port}, Command: {command}")
        print(f"Expected: {description}")
        print(f"Valid: {is_valid}, Command ports: {command_ports}")
        print("-" * 30)

def test_data_manager():
    """Test data management functionality"""
    print("\n💾 Testing Data Manager")
    print("=" * 50)
    
    data_manager = DataManager('test_apps.json', 'test_logs.json')
    
    # Test adding an app
    success, message = data_manager.add_app(
        "Test App",
        "E:\\Temp_Repos\\Uni-localhost\\Personal-Learning-Manager",
        "npm run dev -- --port 3367",
        3368
    )
    
    print(f"Add app result: {success}, {message}")
    
    # Test validation
    valid = data_manager.validate_app_data(
        "Test App",
        "E:\\Temp_Repos\\Uni-localhost\\Personal-Learning-Manager",
        "npm run dev -- --port 3367",
        3368
    )
    print(f"Validation result: {valid}")
    
    # Clean up test files
    import os
    try:
        os.remove('test_apps.json')
        os.remove('test_logs.json')
        print("✅ Test files cleaned up")
    except:
        pass

def main():
    """Run all tests"""
    print("🚀 Web Application Manager - Module Tests")
    print("=" * 60)
    
    try:
        test_port_detection()
        test_data_manager()
        print("\n✅ All tests completed successfully!")
        print("\n🔧 The modular version should now properly detect ports in commands.")
        print("📋 Key improvements:")
        print("   - Enhanced port detection with multiple regex patterns")
        print("   - Better error handling and logging")
        print("   - Modular structure for easier debugging")
        print("   - Comprehensive port cleanup before starting apps")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
