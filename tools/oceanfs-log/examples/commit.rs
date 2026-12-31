use mysql::{prelude::Queryable, Conn, OptsBuilder, Params, Value};
use std::time::{Duration, Instant};
fn main() {
    let opts = |db: Option<&str>| OptsBuilder::new().ip_or_hostname(Some("127.0.0.1")).tcp_port(32881).user(Some("root@fs")).prefer_socket(false).db_name(db.map(String::from));
    Conn::new(opts(None)).unwrap().query_drop("CREATE DATABASE IF NOT EXISTS probe").unwrap();
    let mut c = Conn::new(opts(Some("probe"))).unwrap();
    c.query_drop("CREATE TABLE a (kind TINYINT NOT NULL, id BIGINT NOT NULL, part INT NOT NULL, data LONGBLOB NOT NULL, PRIMARY KEY (kind, id, part))").unwrap();
    c.query_drop("CREATE TABLE b (id BIGINT NOT NULL, part INT NOT NULL, data VARBINARY(4096) NOT NULL, PRIMARY KEY (id, part))").unwrap();
    c.query_drop("CREATE TABLE d (id BIGINT NOT NULL PRIMARY KEY, data VARBINARY(4096) NOT NULL)").unwrap();
    let data = vec![7u8; 40];
    let hex = "07".repeat(40);
    let names = ["ps lob", "text lob", "ps narrow", "text narrow", "ps narrow2", "text narrow2", "select 1"];
    let mut t: Vec<Vec<f64>> = vec![vec![]; names.len()];
    for i in 0..600u64 {
        for v in 0..names.len() {
            std::thread::sleep(Duration::from_millis(4));
            let p = |x: Vec<Value>| Params::Positional(x);
            let s = Instant::now();
            match v {
                0 => c.exec_drop("INSERT INTO a (kind,id,part,data) VALUES (?,?,?,?)", p(vec![0.into(), i.into(), 0.into(), data.clone().into()])),
                1 => c.query_drop(format!("INSERT INTO a (kind,id,part,data) VALUES (1,{i},0,x'{hex}')")),
                2 => c.exec_drop("INSERT INTO b (id,part,data) VALUES (?,?,?)", p(vec![(2 * i).into(), 0.into(), data.clone().into()])),
                3 => c.query_drop(format!("INSERT INTO b (id,part,data) VALUES ({},0,x'{hex}')", 2 * i + 1)),
                4 => c.exec_drop("INSERT INTO d (id,data) VALUES (?,?)", p(vec![(2 * i).into(), data.clone().into()])),
                5 => c.query_drop(format!("INSERT INTO d (id,data) VALUES ({},x'{hex}')", 2 * i + 1)),
                _ => c.query_drop("SELECT 1"),
            }.unwrap();
            t[v].push(s.elapsed().as_secs_f64() * 1e3);
        }
    }
    for (n, v) in names.iter().zip(&mut t) { v.sort_by(f64::total_cmp); println!("TUNE {n:14} median {:.3} p10 {:.3} p90 {:.3}", v[300], v[60], v[540]); }
}
