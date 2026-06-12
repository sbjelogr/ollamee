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
            "name": "llama3:latest",
            "size": "4.7 GB",
            "responses": [
                "I think, therefore I am... a fake model.",
                "42.",
                "Have you tried turning it off and on again?",
                "As a language model, I must inform you that I am not actually a language model.",
                "The answer is yes. Or no. I respond with equal confidence either way.",
                "Fascinating question. I will now generate a response that sounds plausible but means nothing.",
                "Error 404: genuine intelligence not found. Here is a predefined response instead.",
                "Processing... processing... done. My conclusion: more data needed.",
            ],
        },
        {
            "name": "mistral:latest",
            "size": "4.1 GB",
            "responses": [
                "Bonjour! I am Mistral, and this answer was written before you asked.",
                "Oui oui, I have processed your query and randomly selected this response.",
                "My training data consisted entirely of this configuration file.",
                "Je ne sais quoi. That is my answer.",
            ],
        },
        {
            "name": "gemma3:latest",
            "size": "3.3 GB",
            "responses": [
                "Google says hi.",
                "This response was pre-approved by a committee of random number generators.",
                "I am Gemma, and I contain multitudes. Specifically, I contain whatever is in this YAML file.",
                "Your query has been received, ignored, and replaced with this message.",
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
