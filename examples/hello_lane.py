import json
import os
import platform

print("LANE OK", platform.node(), os.cpu_count())
with open("/kaggle/working/lane.json", "w", encoding="utf-8") as fh:
    json.dump({"ok": True, "cpus": os.cpu_count()}, fh)
