from flask import Blueprint

admin_bp = Blueprint('admin', __name__)

from . import routes  # noqa: E402, F401  (circular import intentional — Flask pattern)
from . import dashboard  # noqa: E402, F401  (US-25 admin dashboard route)
