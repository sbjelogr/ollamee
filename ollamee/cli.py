import random
import sys
import time
from pathlib import Path
from typing import Optional

import click
import yaml

from . import __version__
from .config import get_config_path, init_config, load_config

_HISTORY_FILE = Path.home() / ".config" / "ollamee" / "history"
_HELP_TEXT = """\
Commands:
  /clear      Clear the screen
  /bye        Exit
  /?          Show this help
"""


def _find_model(cfg: dict, name: str) -> Optional[dict]:
    for m in cfg.get("models", []):
        if m["name"] == name or m["name"].split(":")[0] == name:
            return m
    return None


def _stream_print(text: str, delay: float) -> None:
    """Print text word by word, return to prompt on Ctrl-C."""
    words = text.split(" ")
    try:
        for i, word in enumerate(words):
            sys.stdout.write(word if i == len(words) - 1 else word + " ")
            sys.stdout.flush()
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    sys.stdout.write("\n\n")
    sys.stdout.flush()


def _repl(model: dict, delay: float) -> None:
    try:
        import readline
        _HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
        try:
            readline.read_history_file(_HISTORY_FILE)
        except FileNotFoundError:
            pass
        import atexit
        atexit.register(readline.write_history_file, _HISTORY_FILE)
    except ImportError:
        pass

    click.echo("Type a message, /? for help, /bye to exit, Ctrl-D to quit.\n")

    while True:
        try:
            line = input(">>> ").strip()
        except EOFError:
            click.echo("")
            break
        except KeyboardInterrupt:
            click.echo("")
            continue

        if not line:
            continue

        # Slash commands
        if line.startswith("/"):
            cmd = line[1:].split()[0].lower()
            if cmd in ("bye", "exit", "quit"):
                break
            elif cmd == "clear":
                click.clear()
            elif cmd in ("?", "help"):
                click.echo(_HELP_TEXT)
            else:
                click.echo(f"Unknown command '{line}'. Type /? for help.")
            continue

        # Multiline block with """
        if line == '"""':
            parts: list[str] = []
            while True:
                try:
                    inner = input("... ")
                    if inner == '"""':
                        break
                    parts.append(inner)
                except EOFError:
                    break
            line = "\n".join(parts).strip()
            if not line:
                continue

        response = random.choice(model.get("responses") or ["..."])
        _stream_print(response, delay)


@click.group()
@click.version_option(__version__, prog_name="ollamee")
def main():
    """ollamee — a fake Ollama server powered by predefined answers."""


@main.command()
@click.argument("model_name", metavar="MODEL")
@click.argument("prompt", required=False)
@click.option("--config", "-c", "config_path", default=None, type=click.Path())
@click.option("--delay", default=None, type=float, help="Stream delay per word")
def run(model_name: str, prompt: Optional[str], config_path: Optional[str], delay: Optional[float]):
    """Run a model interactively (or pass a one-shot PROMPT)."""
    path = Path(config_path) if config_path else None
    cfg = load_config(path)
    if delay is not None:
        cfg["stream_delay"] = delay
    stream_delay: float = cfg.get("stream_delay", 0.03)

    model = _find_model(cfg, model_name)
    if model is None:
        names = ", ".join(m["name"] for m in cfg.get("models", []))
        click.echo(f"Error: model '{model_name}' not found.", err=True)
        if names:
            click.echo(f"Available: {names}", err=True)
        sys.exit(1)

    if prompt:
        response = random.choice(model.get("responses") or ["..."])
        _stream_print(response, stream_delay)
        return

    _repl(model, stream_delay)


@main.command()
@click.option("--host", default=None, help="Host to bind (overrides config)")
@click.option("--port", "-p", default=None, type=int, help="Port to bind (overrides config)")
@click.option("--config", "-c", "config_path", default=None, type=click.Path(), help="Path to config file")
@click.option("--delay", default=None, type=float, help="Stream delay in seconds per word (overrides config)")
def serve(host: Optional[str], port: Optional[int], config_path: Optional[str], delay: Optional[float]):
    """Start the ollamee server."""
    import uvicorn
    from .server import app, setup

    path = Path(config_path) if config_path else None
    config = load_config(path)

    if host:
        config["host"] = host
    if port:
        config["port"] = port
    if delay is not None:
        config["stream_delay"] = delay

    setup(config)

    bind_host = config.get("host", "127.0.0.1")
    bind_port = config.get("port", 11434)

    model_names = [m["name"] for m in config.get("models", [])]
    click.echo(f"ollamee {__version__}")
    click.echo(f"Listening on http://{bind_host}:{bind_port}")
    click.echo(f"Models: {', '.join(model_names) or '(none)'}")
    click.echo("Press Ctrl+C to stop.\n")

    uvicorn.run(app, host=bind_host, port=bind_port, log_level="warning")


@main.group()
def config():
    """Manage ollamee configuration."""


@config.command("init")
@click.option("--path", default=None, type=click.Path(), help="Where to write the config file")
@click.option("--force", is_flag=True, help="Overwrite existing config")
def config_init(path: Optional[str], force: bool):
    """Create a default config file."""
    dest = Path(path) if path else None
    if dest is None:
        dest = get_config_path()

    if dest.exists() and not force:
        click.echo(f"Config already exists at {dest}")
        click.echo("Use --force to overwrite.")
        sys.exit(1)

    from .config import DEFAULT_CONFIG
    dest.parent.mkdir(parents=True, exist_ok=True)
    with open(dest, "w") as f:
        yaml.dump(DEFAULT_CONFIG, f, default_flow_style=False, sort_keys=False)

    click.echo(f"Config written to {dest}")


@config.command("show")
@click.option("--path", default=None, type=click.Path(), help="Path to config file")
def config_show(path: Optional[str]):
    """Print the active configuration."""
    dest = Path(path) if path else None
    cfg = load_config(dest)
    click.echo(yaml.dump(cfg, default_flow_style=False, sort_keys=False), nl=False)


@config.command("path")
def config_path_cmd():
    """Print the default config file path."""
    click.echo(get_config_path())


@main.command("list")
@click.option("--config", "-c", "config_path", default=None, type=click.Path())
def list_models(config_path: Optional[str]):
    """List configured fake models."""
    path = Path(config_path) if config_path else None
    cfg = load_config(path)
    models = cfg.get("models", [])
    if not models:
        click.echo("No models configured.")
        return

    click.echo(f"{'NAME':<30} {'SIZE':<10} RESPONSES")
    click.echo("-" * 60)
    for m in models:
        name = m.get("name", "(unnamed)")
        size = m.get("size", "?")
        count = len(m.get("responses") or [])
        click.echo(f"{name:<30} {size:<10} {count}")
