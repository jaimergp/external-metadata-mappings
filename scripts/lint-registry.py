import json
import sys
from pathlib import Path

exit_code = 0

for path in sys.argv[1:]:
    path = Path(path)
    registry = json.loads(path.read_text())
    for definition in registry["definitions"]:
        if definition["id"].startswith("pkg:virtual/") and definition.get("provides"):
            print(
                f"'{definition['id']}' is a virtual PURL and cannot have 'provides'."
            )
            exit_code = 1

sys.exit(exit_code)
