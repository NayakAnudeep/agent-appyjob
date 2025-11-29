#!/bin/bash

# Job Application Agent - Setup Script

echo "=========================================="
echo "Job Application Agent - Setup"
echo "=========================================="
echo ""

# Check Python version
echo "Checking Python version..."
python_version=$(python3 --version 2>&1 | awk '{print $2}')
echo "Found Python $python_version"

# Create virtual environment
echo ""
echo "Creating virtual environment..."
python3 -m venv venv

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Install dependencies
echo ""
echo "Installing Python dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

# Install Playwright browsers
echo ""
echo "Installing Playwright browsers..."
playwright install chromium

# Setup configuration files
echo ""
echo "Setting up configuration files..."

if [ ! -f .env ]; then
    echo "Creating .env from template..."
    cp .env.example .env
    echo "✓ Created .env file"
    echo "  → Please edit .env and add your credentials"
else
    echo "✓ .env file already exists"
fi

if [ ! -f data/user_profile.json ]; then
    echo "Creating user profile from template..."
    cp data/user_profile_template.json data/user_profile.json
    echo "✓ Created data/user_profile.json"
    echo "  → Please edit data/user_profile.json with your information"
else
    echo "✓ User profile already exists"
fi

# Create logs directory if needed
mkdir -p logs

echo ""
echo "=========================================="
echo "Setup Complete!"
echo "=========================================="
echo ""
echo "Next steps:"
echo "1. Edit .env and add your API keys and credentials"
echo "2. Edit data/user_profile.json with your information"
echo "3. Place your resume PDF in data/resume.pdf"
echo "4. Activate the virtual environment: source venv/bin/activate"
echo "5. Run the agent: python main.py"
echo ""
echo "For more information, see README.md"
echo ""
