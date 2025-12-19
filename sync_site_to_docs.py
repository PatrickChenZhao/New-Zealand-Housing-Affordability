import shutil
from pathlib import Path

SITE_DIR = Path("site")
DOCS_DIR = Path("docs")

def sync_site_to_docs():
    if not SITE_DIR.exists():
        raise FileNotFoundError("❌ site/ directory not found")

    # 删除旧 docs
    if DOCS_DIR.exists():
        shutil.rmtree(DOCS_DIR)

    # 复制 site → docs
    shutil.copytree(SITE_DIR, DOCS_DIR)

    print("✅ site/ successfully synced to docs/")

if __name__ == "__main__":
    sync_site_to_docs()
