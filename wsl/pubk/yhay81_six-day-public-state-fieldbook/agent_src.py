import hashlib
import shutil
from pathlib import Path

source = Path("/kaggle/input/six-day-public-state-agent-source")
root = Path("/kaggle/working/sixday_r4_source")
root.mkdir(parents=True, exist_ok=True)
expected = {'agent_main.py': '5809846fd528f00d1c01d6f58940633604adb7283d1e2f152603697967e3bb89', 'policy.cpp': 'a3f04707615b7c04f3ab4a3c593081c98df2dd091be386aa80a3ffad7c00c1b4', 'submission_bridge.cpp': '2e58be38b2f67e9ed2cfaa97d0534285b2af21c7d4e2be92735e647d4a68a4c5', 'policy_plugin_abi.hpp': '67679edc55b1951deac859d1191a6eb2198868b3b7237beb2266db9788d80345', 'pyrandom.hpp': '3835fe39fbc74b05078022a839dea1c1aff7a9d6d21a1227d4d6cd61a3612d75', 'sim.hpp': 'f483219c22dd9a05c00e28a200aa48d70d4a461915c09b3a0fb36c0330cc554c', 'six_day_budget_guard.hpp': '5cf24ed4099e5b19e9f195869881548f2145a40329fc30d11e682501c3688556'}
for name, digest in expected.items():
    incoming = source / name
    assert hashlib.sha256(incoming.read_bytes()).hexdigest() == digest
    shutil.copyfile(incoming, root / name)
print(f"Verified and staged {len(expected)} separated source files")

import shutil
import subprocess
import tarfile

subprocess.run(
    [
        "g++", "-O3", "-std=c++17", "-shared", "-fPIC",
        "-I.", "-o", "/kaggle/working/agent.so",
        "policy.cpp", "submission_bridge.cpp",
    ],
    cwd=root,
    check=True,
)
shutil.copyfile(root / "agent_main.py", "/kaggle/working/main.py")
archive = "/kaggle/working/sixday-publicstate-agent.tar.gz"
with tarfile.open(archive, "w:gz") as bundle:
    bundle.add("/kaggle/working/main.py", arcname="main.py")
    bundle.add("/kaggle/working/agent.so", arcname="agent.so")
print("Built main.py, agent.so, and the top-level submission archive")

import hashlib
import json
from pathlib import Path

def file_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

print(json.dumps({
    "agent": 'hybrid_sixday_combined_publicstate_r4',
    "policy_sha256": 'a1ee929e5639cffbbf9c7722af147a674f1a973613c8fd0ac4f74bdad07c9355',
    "main_py_sha256": file_hash("/kaggle/working/main.py"),
    "agent_so_sha256": file_hash("/kaggle/working/agent.so"),
    "submission_archive_sha256": file_hash("/kaggle/working/sixday-publicstate-agent.tar.gz"),
    "runtime_features_exclude": ["opponent identity", "seed", "result", "future shops"],
}, indent=2))
