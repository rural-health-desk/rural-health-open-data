# Register the read-only Rural Health Desk Open Data MCP server in Claude Code.
# Run with: bash mcp/claude-code.sh
# Zero API key required. Strictly read-only public hospital and RHTP data.

set -eu

MCP_URL="https://api.ruralhealthdesk.com/mcp"
SERVER_NAME="rural-health-desk"

claude mcp add --transport http "${SERVER_NAME}" "${MCP_URL}"

echo "Registered ${SERVER_NAME} -> ${MCP_URL}"
echo "Verify live health endpoint:"
echo "  curl -s https://api.ruralhealthdesk.com/v1/health"
