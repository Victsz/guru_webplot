import json
from pathlib import Path
json_file = Path("/home/victor/workspace/GuruData/src/guru/core/item_names.json")
item_details = json.loads(json_file.read_text())
item_renames = {k:v["name"] for k,v in item_details.items()}