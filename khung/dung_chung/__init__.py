import yaml
from pathlib import Path
def load_config(path=Path(__file__).resolve().parents[1] / 'config.yaml'): return yaml.safe_load(open(path, encoding='utf-8'))
