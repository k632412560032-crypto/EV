from pathlib import Path
import yaml
ROOT = Path(__file__).resolve().parents[1]
def load_config(path=ROOT / 'config.yaml'):
    return yaml.safe_load(open(path, encoding='utf-8'))
