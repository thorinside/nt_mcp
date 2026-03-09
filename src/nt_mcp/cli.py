"""CLI entry point: serve, rebuild-index, index-status, search."""

from __future__ import annotations

import asyncio
import json
import logging
import sys

import click
from rich.console import Console
from rich.table import Table

console = Console()


@click.group()
@click.option("--verbose", "-v", is_flag=True, help="Enable debug logging")
def cli(verbose: bool) -> None:
    """Disting NT Community RAG MCP Server."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)-8s %(name)s: %(message)s",
        stream=sys.stderr,
    )


@cli.command()
@click.option("--host", default=None, help="Host to bind to")
@click.option("--port", default=None, type=int, help="Port to bind to")
@click.option("--transport", default="streamable-http", type=click.Choice(["streamable-http", "sse", "stdio"]))
def serve(host: str | None, port: int | None, transport: str) -> None:
    """Start the MCP server."""
    from nt_mcp.config import settings
    from nt_mcp.server import mcp

    h = host if host is not None else settings.host
    p = port if port is not None else settings.port

    if transport == "stdio":
        mcp.run(transport="stdio")
    else:
        mcp.run(transport=transport, host=h, port=p)


@cli.command("rebuild-index")
@click.option("--gallery-url", default=None, help="Override gallery URL")
@click.option("--no-cleanup", is_flag=True, help="Keep cloned repos after indexing")
def rebuild_index(gallery_url: str | None, no_cleanup: bool) -> None:
    """Rebuild the vector index from scratch."""
    from nt_mcp.indexing.pipeline import rebuild_index as _rebuild

    stats = asyncio.run(_rebuild(gallery_url=gallery_url, cleanup=not no_cleanup))

    console.print("\n[bold green]Rebuild complete![/]")
    console.print(f"Total chunks: {stats.get('total_chunks', 0)}")
    console.print(f"Plugins: {stats.get('num_plugins', 0)}")

    if stats.get("chunk_types"):
        table = Table(title="Chunk Types")
        table.add_column("Type")
        table.add_column("Count", justify="right")
        for ct, count in sorted(stats["chunk_types"].items()):
            table.add_row(ct, str(count))
        console.print(table)

    if stats.get("languages"):
        table = Table(title="Languages")
        table.add_column("Language")
        table.add_column("Count", justify="right")
        for lang, count in sorted(stats["languages"].items()):
            table.add_row(lang, str(count))
        console.print(table)


@cli.command("index-status")
def index_status() -> None:
    """Show current index statistics."""
    from nt_mcp.storage.vectordb import VectorDB

    db = VectorDB()
    stats = db.stats()

    if stats["total_chunks"] == 0:
        console.print("[yellow]Index is empty. Run 'nt-mcp rebuild-index' to populate.[/]")
        return

    console.print(f"[bold]Total chunks:[/] {stats['total_chunks']}")
    console.print(f"[bold]Plugins indexed:[/] {stats['num_plugins']}")

    if stats.get("chunk_types"):
        table = Table(title="Chunk Types")
        table.add_column("Type")
        table.add_column("Count", justify="right")
        for ct, count in sorted(stats["chunk_types"].items()):
            table.add_row(ct, str(count))
        console.print(table)

    if stats.get("languages"):
        table = Table(title="Languages")
        table.add_column("Language")
        table.add_column("Count", justify="right")
        for lang, count in sorted(stats["languages"].items()):
            table.add_row(lang, str(count))
        console.print(table)


@cli.command()
@click.argument("query")
@click.option("--top-k", "-k", default=5, help="Number of results")
@click.option("--language", "-l", default=None, help="Filter: cpp or lua")
@click.option("--category", "-c", default=None, help="Filter by category")
@click.option("--json-output", "-j", is_flag=True, help="Output as JSON")
def search(query: str, top_k: int, language: str | None, category: str | None, json_output: bool) -> None:
    """Search the plugin index."""
    from nt_mcp.storage.vectordb import VectorDB
    from nt_mcp.tools.search import search_plugins

    db = VectorDB()
    results = search_plugins(db, query, top_k=top_k, language=language, category=category)

    if json_output:
        console.print(json.dumps([r.model_dump() for r in results], indent=2))
        return

    if not results:
        console.print("[yellow]No results found.[/]")
        return

    for i, r in enumerate(results, 1):
        console.print(f"\n[bold cyan]#{i}[/] [bold]{r.plugin_name}[/] by {r.author} "
                      f"({r.language}) — score: {r.similarity_score:.3f}")
        console.print(f"   {r.chunk_type} | {r.file_path}:{r.start_line}-{r.end_line}")
        console.print(f"   {r.github_link}")
        # Show first few lines of content
        lines = r.content.split("\n")[:8]
        for line in lines:
            console.print(f"   [dim]{line}[/]")
        if len(r.content.split("\n")) > 8:
            console.print(f"   [dim]... ({len(r.content.split(chr(10)))} lines total)[/]")
