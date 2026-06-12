import asyncio
import json
import random
import time
from datetime import datetime, timezone
from typing import Any, AsyncIterator, Optional

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, StreamingResponse

app = FastAPI(title="ollamee", version="0.1.0")

_config: dict = {}


def setup(config: dict) -> None:
    global _config
    _config = config


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def _find_model(name: str) -> Optional[dict]:
    for model in _config.get("models", []):
        if model["name"] == name or model["name"].split(":")[0] == name:
            return model
    return None


def _random_response(model: dict) -> str:
    responses = model.get("responses") or ["..."]
    return random.choice(responses)


def _model_info(model: dict) -> dict:
    name = model["name"]
    tag = name.split(":")[-1] if ":" in name else "latest"
    fake_digest = "sha256:" + "".join(random.choices("0123456789abcdef", k=64))
    return {
        "name": name,
        "model": name,
        "modified_at": "2024-01-01T00:00:00Z",
        "size": _parse_size(model.get("size", "4.0 GB")),
        "digest": fake_digest,
        "details": {
            "parent_model": "",
            "format": "gguf",
            "family": name.split(":")[0].split("-")[0],
            "families": [name.split(":")[0].split("-")[0]],
            "parameter_size": "8B",
            "quantization_level": "Q4_0",
        },
    }


def _parse_size(size_str: str) -> int:
    parts = size_str.strip().split()
    value = float(parts[0])
    unit = parts[1].upper() if len(parts) > 1 else "GB"
    units = {"KB": 1024, "MB": 1024**2, "GB": 1024**3, "TB": 1024**4}
    return int(value * units.get(unit, 1024**3))


async def _stream_generate(text: str, model_name: str, delay: float) -> AsyncIterator[bytes]:
    words = text.split(" ")
    for i, word in enumerate(words):
        chunk = word if i == len(words) - 1 else word + " "
        yield json.dumps({
            "model": model_name,
            "created_at": _now(),
            "response": chunk,
            "done": False,
        }).encode() + b"\n"
        await asyncio.sleep(delay)

    yield json.dumps({
        "model": model_name,
        "created_at": _now(),
        "response": "",
        "done": True,
        "done_reason": "stop",
        "context": [],
        "total_duration": random.randint(500_000_000, 3_000_000_000),
        "load_duration": random.randint(1_000_000, 50_000_000),
        "prompt_eval_count": random.randint(10, 60),
        "prompt_eval_duration": random.randint(10_000_000, 100_000_000),
        "eval_count": len(words),
        "eval_duration": random.randint(200_000_000, 2_000_000_000),
    }).encode() + b"\n"


async def _stream_chat(text: str, model_name: str, delay: float) -> AsyncIterator[bytes]:
    words = text.split(" ")
    for i, word in enumerate(words):
        chunk = word if i == len(words) - 1 else word + " "
        yield json.dumps({
            "model": model_name,
            "created_at": _now(),
            "message": {"role": "assistant", "content": chunk},
            "done": False,
        }).encode() + b"\n"
        await asyncio.sleep(delay)

    yield json.dumps({
        "model": model_name,
        "created_at": _now(),
        "message": {"role": "assistant", "content": ""},
        "done": True,
        "done_reason": "stop",
        "total_duration": random.randint(500_000_000, 3_000_000_000),
        "load_duration": random.randint(1_000_000, 50_000_000),
        "prompt_eval_count": random.randint(10, 60),
        "prompt_eval_duration": random.randint(10_000_000, 100_000_000),
        "eval_count": len(words),
        "eval_duration": random.randint(200_000_000, 2_000_000_000),
    }).encode() + b"\n"


# ── Routes ────────────────────────────────────────────────────────────────────

@app.get("/")
async def root():
    return JSONResponse(content="Ollama is running")


@app.get("/api/version")
async def version():
    return {"version": "0.3.0"}  # fake but plausible ollama version


@app.get("/api/tags")
async def list_tags():
    models = [_model_info(m) for m in _config.get("models", [])]
    return {"models": models}


@app.get("/api/ps")
async def list_running():
    return {"models": []}


@app.post("/api/show")
async def show_model(request: Request):
    body = await request.json()
    name = body.get("model") or body.get("name", "")
    model = _find_model(name)
    if not model:
        raise HTTPException(status_code=404, detail=f"model '{name}' not found")
    info = _model_info(model)
    return {
        **info,
        "modelfile": f"# Modelfile for {name}\nFROM {name}\n",
        "parameters": "temperature 0.8\nnum_ctx 4096\n",
        "template": "{{ .Prompt }}",
        "system": "",
        "license": "MIT",
    }


@app.post("/api/generate")
async def generate(request: Request):
    body = await request.json()
    model_name: str = body.get("model", "")
    stream: bool = body.get("stream", True)
    delay: float = _config.get("stream_delay", 0.03)

    model = _find_model(model_name)
    if not model:
        raise HTTPException(status_code=404, detail=f"model '{model_name}' not found")

    text = _random_response(model)

    if stream:
        return StreamingResponse(
            _stream_generate(text, model["name"], delay),
            media_type="application/x-ndjson",
        )

    return {
        "model": model["name"],
        "created_at": _now(),
        "response": text,
        "done": True,
        "done_reason": "stop",
        "context": [],
        "total_duration": random.randint(500_000_000, 3_000_000_000),
        "load_duration": random.randint(1_000_000, 50_000_000),
        "prompt_eval_count": random.randint(10, 60),
        "prompt_eval_duration": random.randint(10_000_000, 100_000_000),
        "eval_count": len(text.split()),
        "eval_duration": random.randint(200_000_000, 2_000_000_000),
    }


@app.post("/api/chat")
async def chat(request: Request):
    body = await request.json()
    model_name: str = body.get("model", "")
    stream: bool = body.get("stream", True)
    delay: float = _config.get("stream_delay", 0.03)

    model = _find_model(model_name)
    if not model:
        raise HTTPException(status_code=404, detail=f"model '{model_name}' not found")

    text = _random_response(model)

    if stream:
        return StreamingResponse(
            _stream_chat(text, model["name"], delay),
            media_type="application/x-ndjson",
        )

    return {
        "model": model["name"],
        "created_at": _now(),
        "message": {"role": "assistant", "content": text},
        "done": True,
        "done_reason": "stop",
        "total_duration": random.randint(500_000_000, 3_000_000_000),
        "load_duration": random.randint(1_000_000, 50_000_000),
        "prompt_eval_count": random.randint(10, 60),
        "prompt_eval_duration": random.randint(10_000_000, 100_000_000),
        "eval_count": len(text.split()),
        "eval_duration": random.randint(200_000_000, 2_000_000_000),
    }


@app.post("/api/pull")
async def pull_model(request: Request):
    body = await request.json()
    name: str = body.get("model") or body.get("name", "")
    stream: bool = body.get("stream", True)

    async def _pull_stream() -> AsyncIterator[bytes]:
        stages = [
            ("pulling manifest", None),
            ("pulling 8934d96d3f08", 0.3),
            ("pulling 8c17c2ebb0ea", 0.5),
            ("pulling f1cd752815fc", 0.7),
            ("pulling fa304d675061", 0.9),
            ("pulling be61bcdf308e", None),
            ("verifying sha256 digest", None),
            ("writing manifest", None),
            ("removing any unused layers", None),
            ("success", None),
        ]
        for status, completed in stages:
            data: dict[str, Any] = {"status": status}
            if completed is not None:
                data["completed"] = int(completed * 1_000_000_000)
                data["total"] = 1_000_000_000
            yield json.dumps(data).encode() + b"\n"
            await asyncio.sleep(0.2)

    if stream:
        return StreamingResponse(_pull_stream(), media_type="application/x-ndjson")

    return {"status": "success"}


@app.delete("/api/delete")
async def delete_model(request: Request):
    body = await request.json()
    name: str = body.get("model") or body.get("name", "")
    model = _find_model(name)
    if not model:
        raise HTTPException(status_code=404, detail=f"model '{name}' not found")
    return JSONResponse(content=None, status_code=200)


@app.post("/api/embeddings")
async def embeddings(request: Request):
    body = await request.json()
    model_name: str = body.get("model", "")
    model = _find_model(model_name)
    if not model:
        raise HTTPException(status_code=404, detail=f"model '{model_name}' not found")

    dims = model.get("embedding_dims", 4096)
    embedding = [random.gauss(0, 1) for _ in range(dims)]
    return {"embedding": embedding}


@app.post("/api/embed")
async def embed(request: Request):
    body = await request.json()
    model_name: str = body.get("model", "")
    model = _find_model(model_name)
    if not model:
        raise HTTPException(status_code=404, detail=f"model '{model_name}' not found")

    dims = model.get("embedding_dims", 4096)
    input_data = body.get("input", [])
    if isinstance(input_data, str):
        input_data = [input_data]
    embeddings = [[random.gauss(0, 1) for _ in range(dims)] for _ in input_data]
    return {
        "model": model["name"],
        "embeddings": embeddings,
        "total_duration": random.randint(10_000_000, 100_000_000),
        "load_duration": random.randint(1_000_000, 10_000_000),
        "prompt_eval_count": sum(len(s.split()) for s in input_data),
    }
