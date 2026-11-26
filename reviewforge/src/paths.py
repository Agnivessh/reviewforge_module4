from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
LOG_DIR = DATA_DIR / "logs"
DB_PATH = DATA_DIR / "reviewforge.db"
ENV_FILE = BASE_DIR / ".env"
IMPORT_DIR = DATA_DIR / "imports" / "flipkart"

def ensure_dirs():
    for d in (DATA_DIR, LOG_DIR, IMPORT_DIR):
        d.mkdir(parents=True, exist_ok=True)

# used by desktop/components.py -> load_product_image()
ASSETS_DIR = BASE_DIR / "assets" / "products"
