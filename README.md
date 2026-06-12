# ollamee

A fake [Ollama](https://ollama.com) server that replies with predefined answers from a config file. Drop-in compatible with any Ollama client.

Useful for testing, demos, CI, or just confusing your colleagues.

## Installation

**With `uv` (recommended):**
```bash
uv tool install /path/to/ollamee
```

**With `pipx`:**
```bash
pipx install /path/to/ollamee
```

**For development:**
```bash
uv pip install -e /path/to/ollamee
```

## Quick start

```bash
# Start the server on the default Ollama port
ollamee serve

# Use it like real Ollama
curl http://localhost:11434/api/generate -d '{
  "model": "llama3",
  "prompt": "Why is the sky blue?"
}'
```

Any client that works with Ollama works with ollamee — just point it at the same address.

## CLI reference

```
ollamee serve              Start the server
ollamee list               List configured models
ollamee config init        Create a default config file
ollamee config show        Print the active configuration
ollamee config path        Print the default config file path
```

**`serve` options:**

| Flag | Default | Description |
|---|---|---|
| `--host` | `127.0.0.1` | Bind address |
| `--port` / `-p` | `11434` | Port |
| `--config` / `-c` | `~/.config/ollamee/config.yaml` | Config file path |
| `--delay` | `0.03` | Seconds between words when streaming |

## Configuration

The config file lives at `~/.config/ollamee/config.yaml` by default. Generate one with:

```bash
ollamee config init
```

```yaml
host: 127.0.0.1
port: 11434
stream_delay: 0.03

models:
  - name: llama3:latest
    size: 4.7 GB
    responses:
      - "I think, therefore I am... a fake model."
      - "42."
      - "Have you tried turning it off and on again?"

  - name: mistral:latest
    size: 4.1 GB
    responses:
      - "Bonjour! I am Mistral, and this answer was written before you asked."
      - "Je ne sais quoi. That is my answer."
```

Each request picks a response at random from the matching model's list. Models can be referenced by full name (`llama3:latest`) or short name (`llama3`).

### Model fields

| Field | Required | Description |
|---|---|---|
| `name` | yes | Model name (e.g. `llama3:latest`) |
| `responses` | yes | List of predefined responses |
| `size` | no | Displayed size in `GET /api/tags` |
| `embedding_dims` | no | Vector size for embedding endpoints (default: `4096`) |

## API compatibility

| Endpoint | Status |
|---|---|
| `POST /api/generate` | Streaming + non-streaming |
| `POST /api/chat` | Streaming + non-streaming |
| `GET /api/tags` | Lists configured models |
| `POST /api/show` | Model details |
| `POST /api/pull` | Fake progress stream |
| `DELETE /api/delete` | Fake delete |
| `POST /api/embeddings` | Random float vectors |
| `POST /api/embed` | Random float vectors |
| `GET /api/version` | Returns `0.3.0` |
| `GET /api/ps` | Empty list |
