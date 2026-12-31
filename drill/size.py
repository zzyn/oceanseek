"""Print the bytes of all values in all tables of one database, for any entry."""
import os
import sys
import time

import pymysql

if sys.argv[2:] == ["physical"]:
    # Merge everything into its final form, then ask the database how much the tables occupy.
    s = pymysql.connect(host="127.0.0.1", port=32881, user="root@sys", password=os.environ["OB_PW"], database="oceanbase", autocommit=True).cursor()
    for setting in ("merger_check_interval='10s'", "ob_compaction_schedule_interval='3s'"):
        try:
            s.execute(f"ALTER SYSTEM SET {setting} TENANT=fs")
        except pymysql.Error:
            pass
    state = "SELECT last_scn, frozen_scn, status FROM CDB_OB_MAJOR_COMPACTION WHERE tenant_id=(SELECT tenant_id FROM DBA_OB_TENANTS WHERE tenant_name='fs')"
    s.execute(state)
    before = s.fetchone()[0]
    s.execute("ALTER SYSTEM MAJOR FREEZE TENANT=fs")
    start = time.time()
    while True:
        time.sleep(1)
        s.execute(state)
        last, frozen, status = s.fetchone()
        if last > before and last == frozen and status == "IDLE":
            break
        if time.time() - start > 400:
            sys.exit("the compaction did not finish")
    s.execute("SELECT COALESCE(SUM(required_size),0) FROM CDB_OB_TABLE_SPACE_USAGE WHERE tenant_name='fs' AND database_name=%s", (sys.argv[1],))
    print(int(s.fetchone()[0]))
    sys.exit()

c = pymysql.connect(host="127.0.0.1", port=32881, user="root@fs", autocommit=True).cursor()
c.execute("SELECT table_name, column_name FROM information_schema.columns WHERE table_schema=%s", (sys.argv[1],))
tables = {}
for table, column in c.fetchall():
    tables.setdefault(table, []).append(column)
total = 0
for table, columns in tables.items():
    parts = "+".join(f"COALESCE(LENGTH(`{x}`),0)" for x in columns)
    c.execute(f"SELECT COALESCE(SUM({parts}),0) FROM `{sys.argv[1]}`.`{table}`")
    total += int(c.fetchone()[0])
print(total)
