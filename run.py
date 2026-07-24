"""Entry point — python run.py starts the dev server."""
import os
from dotenv import load_dotenv

load_dotenv()

from app import create_app  # noqa: E402

app = create_app()

if __name__ == '__main__':
    # A02:2025 Security Misconfiguration — never run debug=True in production.
    # debug mode exposes an interactive debugger with full stack traces and
    # local variable values to any user who can trigger an exception.
    debug_mode = os.environ.get('FLASK_DEBUG', 'False').lower() == 'true'
    app.run(debug=debug_mode)
