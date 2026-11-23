#!/usr/bin/env python3
"""Reconcile complete original historical MIMIT SQL results from distinct successful jobs.

A 47-job original SQL run may contain per-quarter valid results and fail overall
because SQL Server legacy case-insensitive PK conflates genuine original case
variants. Independently proven binary-SHA-256 source-label PK recovery runs
repair only those quarters. The union MUST contain 47 SHA-coherent successful
real original SQL per-quarter proofs, checked against first-party S06 + S04.
Never count failed jobs as verified.
"""
from __future__ import annotations
import argparse,collections,hashlib,json,re
from pathlib import Path
from aggregate_mimit_price_sql_evidence import verify
NAME=re.compile(r"^mimit_prezzi_(\d{4})_Q([1-4])\.tar\.gz$")
def combine(s06_dir,sources,out):
    if not sources:raise ValueError("No real original SQL test-run artifacts supplied")
    valid={}
    duplicates=[]
    for ref,base in sources:
        if not re.fullmatch(r"\d{10,15}",str(ref)):
            raise ValueError("Bad original GitHub SQL run identifier")
        paths=list(base.glob("**/sql_full_original_quarter.json"))
        if not paths:raise ValueError("No successful SQL artifacts from run "+str(ref))
        for file in paths:
            sq=json.loads(file.read_text(encoding="utf-8"))
            m=NAME.fullmatch(sq.get("original_archive",""))
            if not m:raise ValueError("SQL source quarter missing original archive name in "+str(file))
            key=tuple(map(int,m.groups()))
            original=file.parent/"source_qa.json"
            if not original.is_file():
                raise ValueError("A genuine per-quarter SQL proof must carry source S06 report")
            q=json.loads(original.read_text(encoding="utf-8"))
            if q.get("original_archive")!=sq["original_archive"]:
                raise ValueError("SQL proof/source normalization archive mismatch")
            if q.get("original_archive_sha256")!=sq.get("original_archive_sha256"):
                raise ValueError("SQL source SHA mismatch")
            if q.get("normalized_full_fuel_csv_sha256")!=sq.get("normalized_original_csv_sha256"):
                raise ValueError("SQL full original normalized source hash mismatch")
            if q.get("source_exceptions_jsonl_gz_sha256")!=sq.get("source_exception_ledger_sha256"):
                raise ValueError("SQL original exception ledger hash mismatch")
            row={"run_id":str(ref),"source":original,"sql":file,"quality":q,"proof":sq}
            if key in valid:
                old=valid[key]
                for f in ("original_archive_sha256","normalized_original_csv_sha256","source_exception_ledger_sha256","normalized_canonical_all_label_rows","SQL_first_load_rows_exactly_verified"):
                    if old["proof"].get(f)!=sq.get(f):
                        raise ValueError("Incompatible genuine original quarter SQL results for "+str(key)+" "+f)
                # Prefer the stronger binary-label SHA original-key proof if both verified.
                new_is_binary=sq.get("original_fuel_label_binary_SHA256_SQL_primary_key_verified") is True
                old_is_binary=old["proof"].get("original_fuel_label_binary_SHA256_SQL_primary_key_verified") is True
                duplicates.append({"year":key[0],"quarter":key[1],"old_run":old["run_id"],"new_run":str(ref),"recovered_original_binary_key_preferred":new_is_binary})
                if new_is_binary and not old_is_binary:valid[key]=row
            else:valid[key]=row
    if len(valid)!=47:raise ValueError("Exactly 47 genuine original SQL success artifacts required; got "+str(len(valid)))
    if out.exists() and any(out.iterdir()):
        raise ValueError("Destination must be empty to prevent contaminating original SQL provenance")
    out.mkdir(parents=True,exist_ok=True)
    quarters=[]
    for (y,q),row in sorted(valid.items()):
        folder=out/f"{y}_Q{q}"
        folder.mkdir()
        (folder/"sql_full_original_quarter.json").write_text(row["sql"].read_text(encoding="utf-8"),encoding="utf-8")
        (folder/"source_qa.json").write_text(row["source"].read_text(encoding="utf-8"),encoding="utf-8")
        quarters.append({"year":y,"quarter":q,"verified_SQL_run_id":row["run_id"],
            "original_source_sha256":row["proof"]["original_archive_sha256"],
            "SQL_real_original_rows":row["proof"]["SQL_first_load_rows_exactly_verified"],
            "binary_original_label_primary_key_used":row["proof"].get("original_fuel_label_binary_SHA256_SQL_primary_key_verified") is True})
    all_sql=verify(s06_dir,out)
    return {"stage":"S08 47 genuine-original price SQL proofs joined from independently successful real SQL jobs",
      "original_source_complete_verified_quarters":47,
      "all_SQL_original_source_observation_rows":all_sql["source_totals"]["verified_canonical_sql_price_rows"],
      "source_quarantined_original_rows":all_sql["source_totals"]["source_quarantined_price_rows"],
      "original_identical_source_duplicates":all_sql["source_totals"]["source_identical_duplicate_price_rows"],
      "full_original_SQL_legacy_and_binary_schema_provenance":quarters,
      "duplicate_verified_quarter_proofs_consistently_reconciled":duplicates,
      "original_archive_source_SQL_validated_per_quarter":True,
      "unverified_job_replaced_by_real_successful_original_recovery":True,
      "original_SQL_rerun_digest":hashlib.sha256(json.dumps(quarters,sort_keys=True).encode()).hexdigest()}
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--s06-artifacts",type=Path,required=True)
    p.add_argument("--run",nargs=2,action="append",metavar=("RUN_ID","ARTIFACT_DIRECTORY"),required=True)
    p.add_argument("--out-dir",type=Path,required=True)
    p.add_argument("--attestation",type=Path,required=True)
    a=p.parse_args()
    data=combine(a.s06_artifacts,[(run,Path(path)) for run,path in a.run],a.out_dir)
    a.attestation.parent.mkdir(parents=True,exist_ok=True)
    a.attestation.write_text(json.dumps(data,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print("MIMIT_REAL_SOURCE_47_SQL_ORIGINAL_RUNS_RECONCILED",
          json.dumps({k:v for k,v in data.items() if k not in ("full_original_SQL_legacy_and_binary_schema_provenance","duplicate_verified_quarter_proofs_consistently_reconciled")}))
