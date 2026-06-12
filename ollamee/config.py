import os
from pathlib import Path
from typing import Optional

import yaml


DEFAULT_CONFIG: dict = {
    "host": "127.0.0.1",
    "port": 11434,
    "stream_delay": 0.03,
    "models": [
        {
            "name": "normalday:latest",
            "size": "4.7 GB",
            "responses": [
                "Yes.",
                "No.",
                "Maybe",
                "Did you try rebooting?",
                "The answer is yes. Or no. I leave it to you to decide.",
                "Fascinating question.",
                "Koffie?",
                "Please keep your laptop 2m away",
            ],
        },
        {
            "name": "moody:latest",
            "size": "4.1 GB",
            "responses": [
                "No.",
                "Not possible."
            ],
        },
        {
            "name": "friday:latest",
            "size": "3.3 GB",
            "responses": [
                "Reasoning... Someone asked me a question. Probably I should reply. Let me put on some trance music...",
            ],
        },
    ],
}


def get_config_path() -> Path:
    config_home = os.environ.get("XDG_CONFIG_HOME", os.path.expanduser("~/.config"))
    return Path(config_home) / "ollamee" / "config.yaml"


def load_config(path: Optional[Path] = None) -> dict:
    if path is None:
        path = get_config_path()

    if not path.exists():
        return DEFAULT_CONFIG

    with open(path) as f:
        data = yaml.safe_load(f)

    return data if data else DEFAULT_CONFIG


def init_config(path: Optional[Path] = None) -> tuple[Path, bool]:
    if path is None:
        path = get_config_path()

    path.parent.mkdir(parents=True, exist_ok=True)

    if path.exists():
        return path, False

    with open(path, "w") as f:
        yaml.dump(DEFAULT_CONFIG, f, default_flow_style=False, sort_keys=False)

    return path, True
