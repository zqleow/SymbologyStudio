"""Write the OpenAPI document to a file (used to generate the frontend's types).

uv run python -m app.export_openapi ../frontend/openapi.json
"""

import json
import sys
from pathlib import Path

from app.field_catalog import StaticFieldCatalog
from app.main import create_app
from app.settings import Settings


def main() -> None:
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("openapi.json")
    app = create_app(
        Settings(database_url="sqlite:///:memory:", auto_migrate=False),
        field_catalog=StaticFieldCatalog(None),
    )
    target.write_text(json.dumps(app.openapi(), indent=2) + "\n")
    print(f"Wrote {target}")


if __name__ == "__main__":
    main()
