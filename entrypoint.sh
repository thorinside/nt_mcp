#!/bin/sh
set -e

# Start tailscaled with userspace networking (no kernel module needed)
tailscaled --tun=userspace-networking --state=mem: &

# Bring up the Tailscale tunnel
tailscale up --authkey="${TS_AUTH_KEY}" --hostname=nt-mcp --accept-routes

# Start the MCP server
exec nt-mcp serve --transport streamable-http
