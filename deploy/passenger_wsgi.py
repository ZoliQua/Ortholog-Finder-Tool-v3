"""
Phusion Passenger WSGI entry point for FastAPI backend.

Passenger expects a WSGI `application` callable. FastAPI is ASGI, so we use
a2wsgi to bridge ASGI→WSGI for Passenger compatibility.

Alternative: if the hosting supports Passenger with ASGI (Python 3.9+),
use passenger_asgi.py instead.
"""

import sys
import os

# Add the backend directory to Python path
app_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, app_dir)

# Set production environment
os.environ.setdefault("OFT_DEBUG", "false")
os.environ.setdefault("OFT_DATABASE_URL", f"sqlite+aiosqlite:///{app_dir}/data/ortholog.db")
os.environ.setdefault("OFT_APP_NAME", "Ortholog Finder Tool")
os.environ.setdefault("OFT_APP_VERSION", "3.0.0")

from app.main import app

# Try ASGI-to-WSGI bridge
try:
    from a2wsgi import ASGIMiddleware
    application = ASGIMiddleware(app)
except ImportError:
    # Fallback: if a2wsgi is not installed, try uvicorn WSGI
    # This won't work with Passenger but gives a clear error
    raise ImportError(
        "Please install a2wsgi: pip install a2wsgi\n"
        "This is needed to run FastAPI (ASGI) under Passenger (WSGI)."
    )
