"""Alternate variants of fork, mount and first read on one machine and one database."""
import os, random, statistics, subprocess, sys, tempfile, time
V = {
    "previous": ("/tmp/previous", {}), "inline": ("/tmp/now", {}),
    "spin-client": ("/tmp/now", {"OFS_SPIN_C": "1"}), "spin-daemon": ("/tmp/now", {"OFS_SPIN_D": "1"}),
    "spin-both": ("/tmp/now", {"OFS_SPIN_C": "1", "OFS_SPIN_D": "1"}), "e18": ("bin/e18", {}),
}
V = {k: v for k, v in V.items() if os.path.exists(v[0])}
base = tempfile.mkdtemp(); os.mkdir(f"{base}/in")
for i in range(300):
    open(f"{base}/in/f{i}", "wb").write(os.urandom(20000))
env = {k: {**os.environ, **e, "OCEANFS_DATABASE": "v_" + k.replace("-", "_"), "OCEANFS_STATE_DIR": f"/tmp/state-{k}"} for k, (b, e) in V.items()}
def go(k, *a): subprocess.run([V[k][0], *a], env=env[k], check=True, stdout=subprocess.DEVNULL)
for k in V:
    # A shared socket name would mix variants, so each has its own database.
    go(k, "import", f"{base}/in", "main"); go(k, "mount", "main", f"{base}/{k}")
    open(f"{base}/{k}/f7", "rb").read()
got = {k: [] for k in V}
for r in range(int(sys.argv[1])):
    order = list(V); random.shuffle(order)
    for k in order:
        p = f"{base}/{k}-{r}"; t = [time.perf_counter()]
        go(k, "fork", "main", f"b{r}"); t.append(time.perf_counter())
        go(k, "mount", f"b{r}", p); t.append(time.perf_counter())
        with open(f"{p}/f7", "rb") as f: f.read()
        t.append(time.perf_counter()); got[k].append([(b - a) * 1000 for a, b in zip(t, t[1:])])
        time.sleep(0.12); go(k, "unmount", p); time.sleep(0.05)
for k, v in got.items():
    s = sorted(map(sum, v))
    print(f"TUNE {k:12} total median {statistics.median(s):6.2f} p25 {s[len(s)//4]:6.2f} p75 {s[len(s)*3//4]:6.2f}   fork/mount/read", *(round(statistics.median(c), 2) for c in zip(*v)))
