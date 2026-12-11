import sys, pandas as pd, pyarrow as pa, pyarrow.parquet as pq
from python_calamine import CalamineWorkbook
for f in sys.argv[1:]:
    wb=CalamineWorkbook.from_path(f); print(f, wb.sheet_names)
    sh=wb.get_sheet_by_name(wb.sheet_names[0])
    rows=sh.to_python(skip_empty_area=False)
    hdr=[str(h).strip() for h in rows[0]]
    D=pd.DataFrame(rows[1:],columns=hdr).astype(str)
    print(len(D), len(hdr), hdr[:8])
    print(D[['ASMT_YEAR','TAX_YEAR']].value_counts().head() if 'ASMT_YEAR' in D else '')
    pq.write_table(pa.Table.from_pandas(D,preserve_index=False), f.replace('.xlsx','.parquet'), compression='zstd')
