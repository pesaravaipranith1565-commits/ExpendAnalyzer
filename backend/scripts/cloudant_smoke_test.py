"""Smoke-test script for IBM Cloudant Lite connectivity and document CRUD.

Run manually from the backend directory after approval:
    .\\.venv\\Scripts\\python.exe scripts\\cloudant_smoke_test.py
"""

import sys
import uuid
from pathlib import Path

# Ensure backend/ is on sys.path when invoked as a script
BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import settings  # noqa: E402
from app.database import (  # noqa: E402
    CloudantConfigurationError,
    CloudantConnectionError,
    check_database_availability,
    get_cloudant_client,
)


def run_smoke_test() -> int:
    """Execute a safe create/read/verify/delete smoke test on Cloudant."""
    db_name = settings.IBM_CLOUDANT_DB
    doc_id = f"smoke_test:{uuid.uuid4()}"
    test_doc = {
        "_id": doc_id,
        "type": "smoke_test",
        "source": "ExpendAnalyzer",
        "message": "Step 3 Cloudant smoke test",
    }

    client = None
    created = False
    latest_rev = None

    try:
        client = get_cloudant_client(settings)
        check_database_availability(client, db_name)
        print(f"[OK] Connected to Cloudant database '{db_name}'.")

        create_res = client.post_document(db=db_name, document=test_doc).get_result()
        if not create_res.get("ok"):
            print("[FAIL] Document creation did not return ok=True.")
            return 1

        created = True
        latest_rev = create_res.get("rev")
        print(f"[OK] Created test document '{doc_id}'.")

        fetched = client.get_document(db=db_name, doc_id=doc_id).get_result()
        latest_rev = fetched.get("_rev", latest_rev)

        if (
            fetched.get("_id") != doc_id
            or fetched.get("type") != test_doc["type"]
            or fetched.get("source") != test_doc["source"]
            or fetched.get("message") != test_doc["message"]
        ):
            print("[FAIL] Retrieved document data does not match inserted data.")
            return 1

        print(f"[OK] Retrieved and verified test document '{doc_id}'.")
        return 0

    except (CloudantConfigurationError, CloudantConnectionError) as exc:
        print(f"[FAIL] Cloudant error: {exc}")
        return 1
    except Exception:
        print("[FAIL] Unexpected error during Cloudant smoke test.")
        return 1
    finally:
        if created and client is not None:
            try:
                if not latest_rev:
                    doc = client.get_document(db=db_name, doc_id=doc_id).get_result()
                    latest_rev = doc.get("_rev")
                client.delete_document(db=db_name, doc_id=doc_id, rev=latest_rev).get_result()
                print(f"[OK] Deleted test document '{doc_id}'.")
            except Exception:
                print(
                    f"[WARN] Cleanup failed for test document '{doc_id}'. "
                    "Please remove it manually if it still exists."
                )


if __name__ == "__main__":
    sys.exit(run_smoke_test())

