# Termux MCP Bridge

Connect an AI assistant to your Android device through Termux using the Model Context Protocol (MCP).

## Features

The bridge provides eight tools:

1. system_info
2. list_directory
3. read_file
4. write_file
5. delete_file
6. search_files
7. run_command
8. create_directory

## Requirements

- Android device
- Termux
- MCP-compatible AI client

Python, Git and Cloudflared are installed automatically by the installer.

## Quick Install

Run this single command in Termux:

    pkg install -y curl && curl -fsSL https://raw.githubusercontent.com/Rtyuiop699/termux-mcp-bridge/main/install.sh | bash

The installer updates Termux, installs the required packages, clones the project, creates the virtual environment and installs the dependencies.

If the project is already installed, running the same command updates it (it refuses to update when you have local changes).

## Manual Installation

Update Termux:

    pkg update && pkg upgrade
    pkg install python git cloudflared

Clone the repository:

    git clone https://github.com/Rtyuiop699/termux-mcp-bridge.git ~/termux-mcp-bridge

Enter the project directory:

    cd ~/termux-mcp-bridge

Create the virtual environment:

    python -m venv .venv
    source .venv/bin/activate

Install dependencies:

    pip install -r requirements.txt

## Running

Start the bridge:

    bash ~/termux-mcp-bridge/start.sh

The script starts the MCP server and creates a temporary Cloudflare Tunnel.

Copy the displayed MCP endpoint into your MCP-compatible client.

## Security Warning

This project provides powerful access to your Android device.

The tools can read, modify, and delete files and execute commands through Termux.

- Only use this project if you understand Linux and Termux commands.
- Never connect it to an untrusted AI client.
- Never share your tunnel URL with untrusted people.
- Cloudflare Quick Tunnel makes the endpoint reachable over the internet.
- The current version does not implement effective MCP request authentication. The token variable is not access protection.

You are responsible for all actions performed through this bridge and any resulting data loss or damage.

## Project Notes

This repository preserves the original development implementation and its current tool permissions.

Review the source code before use.

## License

No license has been specified yet.
