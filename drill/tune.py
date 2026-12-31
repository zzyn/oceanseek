import os, random, statistics, subprocess, sys, time
sys.path.insert(0, "tools/oceanfs-log/tests")
from functional import BIN
base = {"OFS_PACK_KB": "1024", "OFS_UP": "6", "OFS_OPT": ""}
IN = "LOB_INROW_THRESHOLD=786432"
configs = {
    "base": {}, "up3": {"OFS_UP": "3"}, "up12": {"OFS_UP": "12"},
    "pack256": {"OFS_PACK_KB": "256"}, "pack512": {"OFS_PACK_KB": "512"}, "pack1900": {"OFS_PACK_KB": "1900"},
    "inrow512": {"OFS_PACK_KB": "512", "OFS_OPT": IN}, "inrow700": {"OFS_PACK_KB": "700", "OFS_OPT": IN},
    "inrow512up12": {"OFS_PACK_KB": "512", "OFS_OPT": IN, "OFS_UP": "12"},
    "inrow128": {"OFS_PACK_KB": "128", "OFS_OPT": IN},
    "intable": {"OFS_OPT": "LOB_INROW_THRESHOLD=4096 LOB_INTABLE_THRESHOLD=2097152"},
}
got, forks = {k: [] for k in configs}, {k: [] for k in configs}
for r in range(10):
    order = list(configs); random.shuffle(order)
    for k in order:
        env = {**os.environ, **base, **configs[k], "OCEANFS_DATABASE": f"t{r}_{k}"}
        s = time.perf_counter(); p = subprocess.run([BIN, "import", sys.argv[1], "main"], env=env, capture_output=True, text=True)
        if p.returncode: print(k, p.stderr[:300]); continue
        got[k].append((time.perf_counter() - s) * 1000)
        for i in range(5):
            s = time.perf_counter(); subprocess.run([BIN, "fork", "main", f"b{i}"], env=env, check=True); forks[k].append((time.perf_counter() - s) * 1000)
        subprocess.run([BIN, "stop"], env=env)
        time.sleep(1)
for k in configs:
    v = sorted(got[k]); f = sorted(forks[k])
    if v: print(f"TUNE {k:14} import median {statistics.median(v):7.1f} min {v[0]:7.1f} max {v[-1]:7.1f}   fork median {statistics.median(f):5.2f} min {f[0]:5.2f}")
# Static against dynamic, alternating.
t = {"/tmp/dynamic": [], BIN: []}
for i in range(300):
    for b in t:
        s = time.perf_counter(); subprocess.run([b, "help"], stdout=subprocess.DEVNULL); t[b].append((time.perf_counter() - s) * 1000)
for b, v in t.items(): print("TUNE", os.path.basename(b), "help median", round(statistics.median(v), 3), "min", round(min(v), 3))
