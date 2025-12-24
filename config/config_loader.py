import yaml
from pathlib import Path

CONFIG_PATH = Path(__file__).parent / "settings.yaml"

def load_settings():
    with open(CONFIG_PATH, "r") as f:
        return yaml.safe_load(f)

SETTINGS = load_settings()
