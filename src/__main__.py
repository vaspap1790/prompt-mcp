"""Entry point for the Prompt MCP Server."""

import asyncio
import logging

import mcp.server.stdio

from src.server import create_server

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def _run():
    """Run the MCP server (async)."""
    logger.info("Starting Prompt MCP Server")

    app = create_server()

    async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
        await app.run(
            read_stream,
            write_stream,
            app.create_initialization_options()
        )


def main():
    """Synchronous entry point for the MCP server."""
    asyncio.run(_run())


if __name__ == "__main__":
    main()
