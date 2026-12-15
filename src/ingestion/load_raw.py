import duckdb, pathlib, sys

root = pathlib.Path(__file__).resolve().parents[2]
con = duckdb.connect(str(root / "db" / "loanlens.duckdb"))

for name in ["accepted", "rejected"]:
    src = root / "data/processed" / f"{name}_2007_to_2018Q4.csv.gz"
    out = root / "data/processed" / f"{name}_raw.parquet"
    if out.exists():
        sys.exit(f"{out} already exists, stopping so nothing is overwritten")
    con.execute(f"""COPY (SELECT * FROM read_csv('{src}', header=true, all_varchar=true))
                    TO '{out}' (FORMAT PARQUET, COMPRESSION ZSTD)""")
    con.execute(f"CREATE VIEW {name}_raw AS SELECT * FROM read_parquet('{out}')")
    print(name, con.execute(f"SELECT count(*) FROM {name}_raw").fetchone()[0], "rows")