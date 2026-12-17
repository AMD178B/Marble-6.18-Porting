"""Emit one Kbuild argument per line for a single marble connectivity group."""
from pathlib import Path
import json
import sys

work = Path.cwd()
out = work / "out/rootless"
modules = work / "modules"
batch = out / "batch-e2"
index = int(sys.argv[1])
group = json.loads(Path("config/techpack.json").read_text())[index]
chain = [out / "batch-e1/Module.symvers"]
for previous in (14, 15, 9, *range(16, 27)):
    if previous == index:
        break
    table = batch / str(previous) / "Module.symvers"
    if table.stat().st_size:
        chain.append(table)
else:
    raise ValueError(index)

print("M=" + str(modules / group["path"]))
print("MO=" + str(batch / str(index)))
print("KERNEL_SRC=" + str(work / "common"))
print("KBUILD_EXTRA_SYMBOLS=" + " ".join(map(str, chain)))
for arg in group["command"][6:]:
    if "=" in arg and not arg.startswith(("KBUILD_EXTRA_SYMBOLS", "M=", "KERNEL_SRC=")):
        print(arg.replace("<MODULES_SRC>", str(modules)).replace("<KERNEL_SRC>", str(work / "common")))
