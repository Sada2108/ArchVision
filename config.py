import os
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-me")

DEBUG = os.environ.get("FLASK_DEBUG", "true").lower() == "true"

GENERATED_IMAGES_DIR = os.path.join(BASE_DIR, "generated", "images")
GENERATED_REPORTS_DIR = os.path.join(BASE_DIR, "generated", "reports")

# Image generation provider configuration
IMAGE_PROVIDER = os.environ.get("IMAGE_PROVIDER", "none")

# Cloudflare Workers AI configuration
CLOUDFLARE_ACCOUNT_ID = os.environ.get("CLOUDFLARE_ACCOUNT_ID", None)
CLOUDFLARE_API_TOKEN = os.environ.get("CLOUDFLARE_API_TOKEN", None)
CLOUDFLARE_MODEL = os.environ.get("CLOUDFLARE_MODEL", "@cf/black-forest-labs/flux-1-schnell")

# Backward-compatible alias
IMAGE_API_KEY = CLOUDFLARE_API_TOKEN

# Ensure directories exist
os.makedirs(GENERATED_IMAGES_DIR, exist_ok=True)
os.makedirs(GENERATED_REPORTS_DIR, exist_ok=True)
