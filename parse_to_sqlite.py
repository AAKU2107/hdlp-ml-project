import sqlite3
import sys
import time

def parse_sql_tuples(val_str):
    tuples = []
    i = 0
    n = len(val_str)
    while i < n:
        if val_str[i] == '(':
            i += 1
            cur_tuple = []
            cur_val = []
            in_quote = False
            quote_char = ''
            escape = False
            while i < n:
                c = val_str[i]
                if escape:
                    cur_val.append(c)
                    escape = False
                elif c == '\\':
                    escape = True
                elif in_quote:
                    if c == quote_char:
                        in_quote = False
                    else:
                        cur_val.append(c)
                else:
                    if c in ("'", '"'):
                        in_quote = True
                        quote_char = c
                    elif c == ',':
                        v = ''.join(cur_val).strip()
                        if v.upper() == 'NULL':
                            cur_tuple.append(None)
                        else:
                            cur_tuple.append(v)
                        cur_val = []
                    elif c == ')':
                        v = ''.join(cur_val).strip()
                        if v.upper() == 'NULL':
                            cur_tuple.append(None)
                        else:
                            cur_tuple.append(v)
                        tuples.append(cur_tuple)
                        break
                    else:
                        cur_val.append(c)
                i += 1
        i += 1
    return tuples

def run_extraction():
    start_time = time.time()
    db_path = "db4hls_extracted.db"
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute("PRAGMA synchronous = OFF;")
    cur.execute("PRAGMA journal_mode = MEMORY;")

    # Create tables
    cur.execute("""
    CREATE TABLE design (
        name TEXT, id_design INTEGER, id_algorithm INTEGER, relative_path TEXT, src_files TEXT, testbench_file TEXT
    )""")
    cur.execute("""
    CREATE TABLE configuration_space (
        configuration_space_descriptor TEXT, top_module TEXT, id_configuration_space INTEGER, id_design INTEGER, name TEXT
    )""")
    cur.execute("""
    CREATE TABLE performance_results (
        estimated_clock REAL, target_clock REAL, best_latency INTEGER, worst_latency INTEGER,
        initiation_interval_min INTEGER, initiation_interval_max INTEGER, id_performance_result INTEGER, average_latency INTEGER
    )""")
    cur.execute("""
    CREATE TABLE resource_results (
        hls_ff INTEGER, hls_lut INTEGER, hls_bram INTEGER, hls_dsp INTEGER, id_resource_result INTEGER
    )""")
    cur.execute("""
    CREATE TABLE configuration (
        id_configuration_space INTEGER, hash_configuration TEXT, config TEXT, config_script TEXT
    )""")
    cur.execute("""
    CREATE TABLE implementation (
        timeout REAL, hls_execution_time TEXT, hls_exit_value INTEGER, id_implementation INTEGER,
        id_hls_tool INTEGER, id_host INTEGER, id_performance_results INTEGER, id_resource_results INTEGER,
        timestamp TEXT, hash_configuration TEXT
    )""")

    print("Parsing db4hls.sql...")
    tables_to_load = {
        'design': (6, 'INSERT INTO design VALUES (?,?,?,?,?,?)'),
        'configuration_space': (5, 'INSERT INTO configuration_space VALUES (?,?,?,?,?)'),
        'performance_results': (8, 'INSERT INTO performance_results VALUES (?,?,?,?,?,?,?,?)'),
        'resource_results': (5, 'INSERT INTO resource_results VALUES (?,?,?,?,?)'),
        'configuration': (4, 'INSERT INTO configuration VALUES (?,?,?,?)'),
        'implementation': (10, 'INSERT INTO implementation VALUES (?,?,?,?,?,?,?,?,?,?)')
    }

    line_count = 0
    with open('db4hls.sql', 'r', encoding='utf-8', errors='ignore') as f:
        for line in f:
            if line.startswith('INSERT INTO'):
                parts = line.split()
                tbl = parts[2].strip('`')
                if tbl in tables_to_load:
                    cols_count, query = tables_to_load[tbl]
                    prefix_end = line.find('VALUES') + 6
                    val_str = line[prefix_end:].strip().rstrip(';')
                    tups = parse_sql_tuples(val_str)
                    
                    # sanitize tuple lengths
                    valid_tups = [t for t in tups if len(t) == cols_count]
                    cur.executemany(query, valid_tups)
                    line_count += 1
                    print(f"Loaded {len(valid_tups)} rows into {tbl} (line {line_count})")

    conn.commit()
    print("Creating indices for ultra-fast joins...")
    cur.execute("CREATE INDEX idx_config_hash ON configuration(hash_configuration);")
    cur.execute("CREATE INDEX idx_impl_hash ON implementation(hash_configuration);")
    cur.execute("CREATE INDEX idx_impl_perf ON implementation(id_performance_results);")
    cur.execute("CREATE INDEX idx_impl_res ON implementation(id_resource_results);")
    cur.execute("CREATE INDEX idx_cs_design ON configuration_space(id_design);")
    conn.commit()
    conn.close()
    print(f"Extraction to SQLite complete in {round(time.time() - start_time, 2)} seconds!")

if __name__ == '__main__':
    import os
    run_extraction()
