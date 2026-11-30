from dotenv import load_dotenv
import os

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))

load_dotenv(os.path.join(PROJECT_DIR, ".env"))

# Token file for New Central / CNXOP, set in .env (TOKEN_FILE=cnxop_data.yaml).
# Relative paths are resolved from the project folder, so it works from any cwd.
TOKEN_FILE = os.getenv("TOKEN_FILE", "cnx_data.yaml")
if not os.path.isabs(TOKEN_FILE):
    TOKEN_FILE = os.path.join(PROJECT_DIR, TOKEN_FILE)
