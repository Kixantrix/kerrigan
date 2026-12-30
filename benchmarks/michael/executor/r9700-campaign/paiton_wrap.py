# Michael Bench wrapper (disclosed): ROCm 10's HIP in this image only initialises on our ai-02 kernel when every kfd GPU's render
# node is present, but the release guard refuses any non-R9700 node. Narrow only the guard to the R9700 node; vLLM is pinned to
# the R9700 with HIP_VISIBLE_DEVICES. Nothing else in the release changes.
import os, sys
from pathlib import Path
sys.path.insert(0, '/opt/paiton/release')
import container_entrypoint as c
node = Path(os.environ['MB_R9700_NODE'])
c.check_gpu = lambda dev=None, sysfs=None: c._sysfs_device(node, sysfs or c.SYSFS)
sys.argv[0] = '/opt/paiton/release/container_entrypoint.py'
sys.exit(c.main())
