#!/bin/bash
# bench.sh <rounds> <files> <entry>...   Every run has an empty database; the order rotates.
rounds=$1 files=$2; shift 2
entries=("$@"); n=${#entries[@]}; failed=0
for ((r = 0; r < rounds; r++)); do
  for ((i = 0; i < n; i++)); do
    # Rotate, and reverse in every second cycle.
    k=$(( (r / n) % 2 ? (r + n - 1 - i) % n : (r + i) % n )); who=${entries[$k]}
    db="r${r}_f${files}_${who}_$(id -un)"
    export OCEANFS_DATABASE=$db OCEANFS_DB=$db OCEANFS_DB_PREFIX=$db
    export OCEANFS_RUNTIME_DIR=/tmp/$db OCEANFS_STATE_DIR=/tmp/$db
    export BENCH_USAGE="python3 $PWD/drill/size.py $db $PHYSICAL" OCEANFS_BIN=$PWD/bin/$who
    [ -n "$CREATE_DATABASE" ] && mysql -h127.0.0.1 -P32881 -uroot@fs -e "CREATE DATABASE IF NOT EXISTS $db"
    if out=$(timeout 900 python3 tools/oceanfs-log/tests/benchmark.py "$files" 2>&1); then
      echo "RESULT $(id -un) $r $i $who $(echo "$out" | tr -d '\n ')"
    else
      echo "FAILED $(id -un) $r $i $who"; echo "$out" | tail -8; failed=1
    fi
    pkill -x "$who"; sleep 2
  done
done
exit $failed
