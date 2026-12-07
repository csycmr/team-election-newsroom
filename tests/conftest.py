import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["APP_MODE"] = "demo"
os.environ["DATABASE_URL"] = "sqlite:///data/processed/test_election_newsroom.db"
os.environ["STORAGE_BACKEND"] = "sqlite"
# Tests must not use paid/external integrations from the developer's .env.
os.environ["OPENAI_API_KEY"] = ""
os.environ["GOOGLE_FACT_CHECK_ENABLED"] = "false"
os.environ["CMS_ENABLED"] = "false"

