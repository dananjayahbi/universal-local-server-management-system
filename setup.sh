#!/bin/bash

# Installation script for Universal Local Server Management System

echo "Setting up Universal Local Server Management System..."

# Check if Python is installed
if ! command -v python &> /dev/null; then
    echo "Error: Python is not installed. Please install Python 3.8 or higher."
    exit 1
fi

# Check Python version
python_version=$(python --version 2>&1 | cut -d' ' -f2)
echo "Found Python version: $python_version"

# Install requirements
echo "Installing Python dependencies..."
pip install -r requirements.txt

if [ $? -eq 0 ]; then
    echo "Dependencies installed successfully!"
    echo ""
    echo "To run the application, use:"
    echo "python main.py"
    echo ""
    echo "Setup complete!"
else
    echo "Error installing dependencies. Please check your Python and pip installation."
    exit 1
fi
