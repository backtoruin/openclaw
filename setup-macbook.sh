#!/usr/bin/env bash
# OpenClaw — MacBook Air M5 Setup Script
# Run section by section, not all at once.
# Start here if you already have Homebrew working (brew --version shows 5.x).
# ─────────────────────────────────────────────────────────────────────────────

set -e  # stop on any error

echo "==> OpenClaw setup starting..."

# ── SECTION 1: Fix Python venv with Python 3.11 ───────────────────────────────
echo ""
echo "── Section 1: Python 3.11 virtual environment ──"

# Recreate venv pointing at the Homebrew Python 3.11 binary
cd ~/Projects/aenigma
rm -rf aenigma_env
python3.11 -m venv aenigma_env
source aenigma_env/bin/activate

python3 --version | grep -q "3.11" && echo "✓ Python 3.11 confirmed" || { echo "✗ Still not 3.11 — check brew install python@3.11"; exit 1; }

# ── SECTION 2: Install Ollama ─────────────────────────────────────────────────
echo ""
echo "── Section 2: Ollama ──"
echo "Download Ollama from https://ollama.ai and install the macOS app."
echo "Once the Ollama menu bar icon appears, press ENTER to continue."
read -r _

# Verify Ollama CLI is on PATH
if ! command -v ollama &>/dev/null; then
    # Ollama installs to /usr/local/bin on macOS
    export PATH="/usr/local/bin:$PATH"
fi

ollama --version && echo "✓ Ollama is installed" || { echo "✗ Ollama not found — make sure the app is running"; exit 1; }

# ── SECTION 3: Pull local models ─────────────────────────────────────────────
echo ""
echo "── Section 3: Pull AI models ──"
echo "Pulling mistral (4 GB — your default workhorse)..."
ollama pull mistral

echo ""
echo "Pulling llama3.2:3b (2 GB — fast, for quick tasks)..."
ollama pull llama3.2:3b

echo ""
ollama list
echo "✓ Models ready"

# ── SECTION 4: Clone openclaw project ────────────────────────────────────────
echo ""
echo "── Section 4: OpenClaw MCP server ──"

cd ~/Projects/aenigma

if [ ! -d "openclaw" ]; then
    git clone https://github.com/backtoruin/openclaw.git
    cd openclaw
    git checkout claude/macbook-ai-agent-setup-WAe7n
else
    cd openclaw
    git pull origin claude/macbook-ai-agent-setup-WAe7n
fi

# ── SECTION 5: Install Python dependencies ───────────────────────────────────
echo ""
echo "── Section 5: Install dependencies ──"
source ~/Projects/aenigma/aenigma_env/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
echo "✓ Dependencies installed"

# ── SECTION 6: Create .env ───────────────────────────────────────────────────
echo ""
echo "── Section 6: Environment config ──"

if [ ! -f .env ]; then
    cp .env.example .env
    echo ""
    echo "Your .env file is at: ~/Projects/aenigma/openclaw/.env"
    echo ""
    echo "Add your Anthropic API key to unlock hybrid mode (Claude for complex tasks)."
    echo "Leave it blank to run 100% locally with Ollama. Either way works."
    echo ""
    echo "To edit: nano ~/Projects/aenigma/openclaw/.env"
    echo "         (or open in any text editor)"
else
    echo "✓ .env already exists — skipping"
fi

# ── SECTION 7: Test the MCP server ───────────────────────────────────────────
echo ""
echo "── Section 7: Verify server starts ──"
cd ~/Projects/aenigma/openclaw
source ~/Projects/aenigma/aenigma_env/bin/activate

python3 -c "
import server
tools = list(server.mcp._tool_manager._tools.keys())
print(f'✓ MCP server loads OK — {len(tools)} tools: {tools}')
"

# ── SECTION 8: Configure Claude Desktop ──────────────────────────────────────
echo ""
echo "── Section 8: Claude Desktop MCP config ──"

CLAUDE_CONFIG="$HOME/Library/Application Support/Claude/claude_desktop_config.json"
OPENCLAW_DIR="$HOME/Projects/aenigma/openclaw"
PYTHON_BIN="$HOME/Projects/aenigma/aenigma_env/bin/python3"

mkdir -p "$(dirname "$CLAUDE_CONFIG")"

if [ -f "$CLAUDE_CONFIG" ]; then
    echo "Claude Desktop config already exists at:"
    echo "  $CLAUDE_CONFIG"
    echo ""
    echo "Add this block inside the 'mcpServers' object:"
    echo ""
    cat <<EOF
    "openclaw": {
      "command": "$PYTHON_BIN",
      "args": ["$OPENCLAW_DIR/server.py"],
      "env": {
        "OLLAMA_MODEL": "mistral"
      }
    }
EOF
else
    cat > "$CLAUDE_CONFIG" <<EOF
{
  "mcpServers": {
    "openclaw": {
      "command": "$PYTHON_BIN",
      "args": ["$OPENCLAW_DIR/server.py"],
      "env": {
        "OLLAMA_MODEL": "mistral"
      }
    }
  }
}
EOF
    echo "✓ Claude Desktop config written to:"
    echo "  $CLAUDE_CONFIG"
fi

echo ""
echo "══════════════════════════════════════════════════════"
echo "  OpenClaw setup complete!"
echo ""
echo "  To use:"
echo "  1. Make sure Ollama is running (menu bar icon)"
echo "  2. Restart Claude Desktop app"
echo "  3. In Claude Desktop, your 11 OpenClaw tools will"
echo "     appear automatically as MCP tools"
echo ""
echo "  Tools: ask, add_reminder, list_reminders,"
echo "         complete_reminder, delete_reminder,"
echo "         add_job, list_jobs, update_job,"
echo "         draft_cover_letter, triage_emails,"
echo "         draft_email_reply"
echo ""
echo "  Running fully local (no API key)? Set OLLAMA_MODEL"
echo "  in .env to your preferred model."
echo ""
echo "  Want hybrid mode? Add ANTHROPIC_API_KEY to .env."
echo "  Simple tasks → Ollama (free). Complex → Claude (paid)."
echo "══════════════════════════════════════════════════════"
