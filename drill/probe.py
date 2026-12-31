"""Where does the time of one fork, mount and read go? Run as root or as an ordinary user."""
import os, statistics, subprocess, sys, time
sys.path.insert(0, "tools/oceanfs-log/tests")
from functional import BIN, run, write
import tempfile
DYNAMIC = "/tmp/dynamic"
base = tempfile.mkdtemp()
os.mkdir(f"{base}/in")
for i in range(300):
    write(f"{base}/in/f{i}", os.urandom(20000))
run("import", f"{base}/in", "main"); run("mount", "main", f"{base}/work")

def timed(*cmd, n=30, f=None):
    out = []
    for i in range(n):
        c = [x.replace("%", str(i)) for x in cmd]
        s = time.perf_counter(); subprocess.run(c, check=True, stdout=subprocess.DEVNULL); out.append((time.perf_counter() - s) * 1000)
        if f: f(i)
        time.sleep(0.15)
    out.sort()
    print(f"{' '.join(map(os.path.basename, cmd)):42} median {statistics.median(out):6.2f}  min {out[0]:6.2f}  p90 {out[int(n*.9)]:6.2f}")

timed("/bin/true"); timed(DYNAMIC, "help"); timed(BIN, "help"); timed(BIN, "list"); timed(BIN, "fork", "main", "b%")
reads = []
def after(i):
    s = time.perf_counter()
    with open(f"{base}/p{i}/f7", "rb") as f: f.read()
    reads.append((time.perf_counter() - s) * 1000)
    run("unmount", f"{base}/p{i}")
timed(BIN, "mount", "b%", f"{base}/p%", f=after)
print("first read median", round(statistics.median(reads), 2), "min", round(min(reads), 2))
pid = subprocess.run(["pgrep", "-f", f"{BIN} daemon"], capture_output=True, text=True).stdout.split()[0]
tr = subprocess.Popen(["sudo", "strace", "-f", "-ttt", "-s", "60", "-p", pid, "-o", "/tmp/daemon.strace"], stderr=subprocess.DEVNULL)
time.sleep(1)
for i in (1000, 1001):
    subprocess.run(["strace", "-ttt", "-s", "60", "-o", f"/tmp/fork{i}", BIN, "fork", "main", f"b{i}"])
    subprocess.run(["strace", "-ttt", "-s", "60", "-o", f"/tmp/mount{i}", BIN, "mount", f"b{i}", f"{base}/p{i}"])
    open(f"{base}/p{i}/f7", "rb").read()
    time.sleep(0.5)
subprocess.run(["sudo", "pkill", "strace"]); time.sleep(0.5)
for f in ("/tmp/fork1001", "/tmp/mount1001"):
    print("=====", f); print(open(f).read())
subprocess.run(["sudo", "chmod", "a+r", "/tmp/daemon.strace"])
lines = open("/tmp/daemon.strace").read().splitlines()
start = float(open("/tmp/fork1001").readline().split()[0]); end = start + 0.2
print("===== daemon"); print("\n".join(l[:170] for l in lines if start <= float(l.split()[1]) <= end))
run("stop")
os.environ["OCEANFS_DATABASE"] = "traced"
subprocess.run(["timeout", "-k", "2", "15", "strace", "-f", "-ttt", "-s", "50", "-e", "trace=network,read,write,execve,exit_group,futex", "-o", "/tmp/import", BIN, "import", sys.argv[1], "main"])
subprocess.run("grep -aE 'connect|sendto|recvfrom|execve|exit_group|accept|CREATE|SELECT|INSERT' /tmp/import | cut -c1-150 | head -400", shell=True)
