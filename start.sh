#!/bin/bash
echo ""
echo "  ╔═══════════════════════════════════════╗"
echo "  ║       Shop Manager - Starting...      ║"
echo "  ╚═══════════════════════════════════════╝"
echo ""

cd "$(dirname "$0")"

# Check if Flask is installed
if ! python3 -c "import flask" 2>/dev/null; then
    echo "  Installing dependencies..."
    pip3 install -r requirements.txt
fi

echo "  Open your browser at: http://localhost:5000"
echo "  Press Ctrl+C to stop the server"
echo ""

python3 app.py
