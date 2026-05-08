"""CLI entry point: serve, rebuild-index, index-status, search, export-index, import-index, deploy-index."""

from __future__ import annotations

import asyncio
import json
import logging
import shutil
import subprocess
import sys
from pathlib import Path

import click
from rich.console import Console
from rich.table import Table

console = Console()

DEFAULT_BUNDLE = "index-bundle.json.gz"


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
@click.option("--allowed-host", multiple=True, help="Allowed Host header values (for reverse proxy / fly.io)")
def serve(host: str | None, port: int | None, transport: str, allowed_host: tuple[str, ...]) -> None:
    """Start the MCP server."""
    from mcp.server.transport_security import TransportSecuritySettings

    from nt_mcp.config import settings
    from nt_mcp.server import mcp

    h = host if host is not None else settings.host
    p = port if port is not None else settings.port

    mcp.settings.host = h
    mcp.settings.port = p

    # Merge CLI --allowed-host flags with ALLOWED_HOSTS env var
    hosts = list(allowed_host)
    if settings.allowed_hosts:
        hosts.extend(h.strip() for h in settings.allowed_hosts.split(",") if h.strip())

    if hosts:
        mcp.settings.transport_security = TransportSecuritySettings(
            enable_dns_rebinding_protection=True,
            allowed_hosts=hosts,
        )

    mcp.run(transport=transport)


@cli.command("rebuild-index")
@click.option("--gallery-url", default=None, help="Override gallery URL")
@click.option("--no-cleanup", is_flag=True, help="Keep cloned repos after indexing")
@click.option("--export", "export_path", default=None, is_flag=False, flag_value=DEFAULT_BUNDLE,
              help=f"Export bundle after rebuild (default: {DEFAULT_BUNDLE})")
def rebuild_index(gallery_url: str | None, no_cleanup: bool, export_path: str | None) -> None:
    """Rebuild the vector index from scratch."""
    from nt_mcp.indexing.pipeline import rebuild_index as _rebuild

    stats = asyncio.run(_rebuild(gallery_url=gallery_url, cleanup=not no_cleanup))

    console.print("\n[bold green]Rebuild complete![/]")
    console.print(f"Total chunks: {stats.get('total_chunks', 0)}")
    console.print(f"Plugins: {stats.get('num_plugins', 0)}")

    _print_stats_tables(stats)

    if export_path:
        from nt_mcp.storage.vectordb import VectorDB
        db = VectorDB()
        output = Path(export_path)
        count = db.export_index(output)
        size_mb = output.stat().st_size / (1024 * 1024)
        console.print(f"\n[bold green]Exported {count} chunks to {output} ({size_mb:.1f} MB)[/]")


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
    _print_stats_tables(stats)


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


@cli.command("export-index")
@click.argument("output", default=DEFAULT_BUNDLE)
def export_index(output: str) -> None:
    """Export the local index to a gzipped bundle for deployment.

    Produces a single file containing all chunks, embeddings, and metadata.
    Upload this to your server and import with 'nt-mcp import-index'.
    """
    from nt_mcp.storage.vectordb import VectorDB

    db = VectorDB()
    output_path = Path(output)

    try:
        count = db.export_index(output_path)
    except ValueError as e:
        console.print(f"[red]Error:[/] {e}")
        raise SystemExit(1)

    size_mb = output_path.stat().st_size / (1024 * 1024)
    console.print(f"[bold green]Exported {count} chunks to {output_path} ({size_mb:.1f} MB)[/]")


@cli.command("import-index")
@click.argument("input_file", default=DEFAULT_BUNDLE)
def import_index(input_file: str) -> None:
    """Import an index bundle, replacing the current index.

    Use this on the server to load an index built locally with 'nt-mcp export-index'.
    """
    from nt_mcp.storage.vectordb import VectorDB

    input_path = Path(input_file)
    if not input_path.exists():
        console.print(f"[red]Error:[/] File not found: {input_path}")
        raise SystemExit(1)

    db = VectorDB()

    try:
        count = db.import_index(input_path)
    except ValueError as e:
        console.print(f"[red]Error:[/] {e}")
        raise SystemExit(1)

    console.print(f"[bold green]Imported {count} chunks from {input_path}[/]")
    stats = db.stats()
    console.print(f"Plugins: {stats.get('num_plugins', 0)}")
    _print_stats_tables(stats)


@cli.command("deploy-index")
@click.option("--app", "-a", required=True, help="Fly.io app name")
@click.option("--bundle", "-b", default=DEFAULT_BUNDLE, help=f"Bundle file to deploy (default: {DEFAULT_BUNDLE})")
@click.option("--remote-dir", default="/data", help="Remote directory on fly.io volume (default: /data)")
def deploy_index(app: str, bundle: str, remote_dir: str) -> None:
    """Deploy a local index bundle to a fly.io app.

    Uploads the bundle and imports it on the remote server. Requires the 'fly' CLI.

    \b
    Typical workflow:
      nt-mcp rebuild-index --export    # rebuild + export locally
      nt-mcp deploy-index --app myapp  # push to fly.io
    """
    bundle_path = Path(bundle)
    if not bundle_path.exists():
        console.print(f"[red]Error:[/] Bundle not found: {bundle_path}")
        console.print("Run 'nt-mcp rebuild-index --export' first.")
        raise SystemExit(1)

    # Check fly CLI is available
    if not shutil.which("fly"):
        console.print("[red]Error:[/] 'fly' CLI not found. Install it: https://fly.io/docs/flyctl/install/")
        raise SystemExit(1)

    size_mb = bundle_path.stat().st_size / (1024 * 1024)
    remote_bundle = f"{remote_dir}/{bundle_path.name}"

    # Step 1: Upload bundle via fly ssh sftp
    console.print(f"Uploading {bundle_path.name} ({size_mb:.1f} MB) to {app}:{remote_bundle} ...")
    result = subprocess.run(
        ["fly", "ssh", "sftp", "shell", "-a", app],
        input=f"put {bundle_path} {remote_bundle}\n".encode(),
        capture_output=True,
    )
    if result.returncode != 0:
        console.print(f"[red]Upload failed:[/] {result.stderr.decode().strip()}")
        raise SystemExit(1)
    console.print("[green]Upload complete.[/]")

    # Step 2: Import on the remote server
    console.print("Importing index on remote server...")
    result = subprocess.run(
        ["fly", "ssh", "console", "-a", app, "-C",
         f"sh -c 'nt-mcp import-index {remote_bundle} && rm {remote_bundle}'"],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        console.print(f"[red]Import failed:[/] {result.stderr.strip()}")
        raise SystemExit(1)

    # Show remote output
    if result.stdout.strip():
        for line in result.stdout.strip().split("\n"):
            console.print(f"  [dim]{line}[/]")

    console.print(f"\n[bold green]Index deployed to {app}![/]")


@cli.command("publish-index")
@click.option("--app", "-a", required=True, help="Fly.io app name")
@click.option("--gallery-url", default=None, help="Override gallery URL")
@click.option("--no-cleanup", is_flag=True, help="Keep cloned repos after indexing")
@click.option("--bundle", "-b", default=DEFAULT_BUNDLE, help=f"Bundle file path (default: {DEFAULT_BUNDLE})")
@click.option("--remote-dir", default="/data", help="Remote directory on fly.io volume (default: /data)")
def publish_index(app: str, gallery_url: str | None, no_cleanup: bool, bundle: str, remote_dir: str) -> None:
    """Rebuild, export, and deploy index to fly.io in one step.

    \b
    Does everything:
      1. Rebuilds the local index (fetch gallery → clone → chunk → embed → store)
      2. Exports to a bundle file
      3. Uploads to fly.io and imports on the remote server

    \b
    Usage:
      nt-mcp publish-index --app myapp
    """
    from nt_mcp.indexing.pipeline import rebuild_index as _rebuild
    from nt_mcp.storage.vectordb import VectorDB

    # Step 1: Rebuild
    console.print("[bold]Step 1/3: Rebuilding index...[/]")
    stats = asyncio.run(_rebuild(gallery_url=gallery_url, cleanup=not no_cleanup))
    console.print(f"[green]Rebuilt: {stats.get('total_chunks', 0)} chunks from {stats.get('num_plugins', 0)} plugins[/]")

    # Step 2: Export
    console.print(f"\n[bold]Step 2/3: Exporting bundle...[/]")
    db = VectorDB()
    bundle_path = Path(bundle)
    count = db.export_index(bundle_path)
    size_mb = bundle_path.stat().st_size / (1024 * 1024)
    console.print(f"[green]Exported {count} chunks ({size_mb:.1f} MB)[/]")

    # Step 3: Deploy
    console.print(f"\n[bold]Step 3/3: Deploying to {app}...[/]")
    if not shutil.which("fly"):
        console.print("[red]Error:[/] 'fly' CLI not found. Install it: https://fly.io/docs/flyctl/install/")
        console.print(f"Bundle saved at {bundle_path} — you can deploy manually later with:")
        console.print(f"  nt-mcp deploy-index --app {app}")
        raise SystemExit(1)

    remote_bundle = f"{remote_dir}/{bundle_path.name}"

    console.print(f"  Uploading {bundle_path.name}...")
    result = subprocess.run(
        ["fly", "ssh", "sftp", "shell", "-a", app],
        input=f"put {bundle_path} {remote_bundle}\n".encode(),
        capture_output=True,
    )
    if result.returncode != 0:
        console.print(f"[red]Upload failed:[/] {result.stderr.decode().strip()}")
        console.print(f"Bundle saved at {bundle_path} — deploy manually with:")
        console.print(f"  nt-mcp deploy-index --app {app}")
        raise SystemExit(1)

    console.print("  Importing on remote server...")
    result = subprocess.run(
        ["fly", "ssh", "console", "-a", app, "-C",
         f"sh -c 'nt-mcp import-index {remote_bundle} && rm {remote_bundle}'"],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        console.print(f"[red]Import failed:[/] {result.stderr.strip()}")
        raise SystemExit(1)

    if result.stdout.strip():
        for line in result.stdout.strip().split("\n"):
            console.print(f"  [dim]{line}[/]")

    console.print(f"\n[bold green]Published index to {app}![/]")


def _print_stats_tables(stats: dict) -> None:
    """Print chunk type and language tables from stats dict."""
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
