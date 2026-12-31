"""Print the bytes of all values in all tables of one database, for any entry."""
import sys
import pymysql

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
