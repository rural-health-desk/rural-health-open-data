# Register the read-only Rural Health Desk Open Data MCP server in Claude Code.
# Run with: bash mcp/claude-code.sh
# Zero API key required. Strictly read-only public hospital and RHTP data.

set -eu

MCP_URL="https://rhd-open-data.jbrilliant97.workers.dev/mcp"
SERVER_NAME="rural-health-desk"

claude mcp add --transport http "${SERVER_NAME}" "${MCP_URL}"

echo "Registered ${SERVER_NAME} -> ${MCP_URL}"
echo "Verify live health endpoint:"
echo "  curl -s https://rhd-open-data.jbrilliant97.workers.dev/v1/health"
