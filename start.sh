#!/bin/bash

echo "============================================"
echo "PatchGuard - Quick Start Script"
echo "============================================"
echo ""

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check Python version
PYTHON_CMD=""
for cmd in python3.14 python3.13 python3.12 python3.11 python3 python; do
    if command -v $cmd &> /dev/null; then
        VERSION=$($cmd --version 2>&1 | grep -oP '3\.(11|12|13|14)')
        if [ ! -z "$VERSION" ]; then
            PYTHON_CMD=$cmd
            echo -e "${GREEN}[OK]${NC} Found Python $($cmd --version 2>&1 | awk '{print $2}') at $cmd"
            break
        fi
    fi
done

if [ -z "$PYTHON_CMD" ]; then
    echo -e "${RED}[ERROR]${NC} Python 3.11 through 3.14 required"
    echo "Current version:"
    python3 --version 2>&1 || python --version 2>&1
    echo ""
    echo "Please install Python 3.11-3.13 and try again."
    exit 1
fi

echo ""

# Backend setup
echo "============================================"
echo "Setting up Backend..."
echo "============================================"
cd backend

if [ ! -d ".venv" ]; then
    echo "Creating virtual environment..."
    $PYTHON_CMD -m venv .venv
    if [ $? -ne 0 ]; then
        echo -e "${RED}[ERROR]${NC} Failed to create virtual environment"
        exit 1
    fi
fi

echo "Activating virtual environment..."
source .venv/bin/activate

echo "Installing Python dependencies..."
pip install -q -r requirements.txt
if [ $? -ne 0 ]; then
    echo -e "${RED}[ERROR]${NC} Failed to install Python dependencies"
    exit 1
fi

echo -e "${GREEN}[OK]${NC} Backend setup complete"
echo ""

# Frontend setup
echo "============================================"
echo "Setting up Frontend..."
echo "============================================"
cd ../frontend

if [ ! -d "node_modules" ]; then
    echo "Installing npm dependencies..."
    npm install --legacy-peer-deps
    if [ $? -ne 0 ]; then
        echo -e "${RED}[ERROR]${NC} Failed to install npm dependencies"
        exit 1
    fi
fi

echo -e "${GREEN}[OK]${NC} Frontend setup complete"
echo ""

# Demo repo setup
echo "============================================"
echo "Setting up Demo Repository..."
echo "============================================"
cd ../demo-repo

if [ ! -d "node_modules" ]; then
    echo "Installing demo repo dependencies..."
    npm install
    if [ $? -ne 0 ]; then
        echo -e "${YELLOW}[WARNING]${NC} Demo repo dependencies failed (non-critical)"
    else
        echo -e "${GREEN}[OK]${NC} Demo repo setup complete"
    fi
else
    echo -e "${GREEN}[OK]${NC} Demo repo already configured"
fi

cd ..

echo ""
echo "============================================"
echo "Setup Complete!"
echo "============================================"
echo ""
echo "To start PatchGuard:"
echo ""
echo "1. Start Backend (in terminal 1):"
echo "   cd backend"
echo "   source .venv/bin/activate"
echo "   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000"
echo ""
echo "2. Start Frontend (in terminal 2):"
echo "   cd frontend"
echo "   npm run dev"
echo ""
echo "3. Open browser:"
echo "   http://localhost:5173"
echo ""
echo "See SETUP.md for detailed instructions."
echo "See DEMO.md for demo script."
echo ""
