"""S03: GDELT documentation snapshots, bounded pilot and offline checks (decisions D11, D12).

usage (WDS_GDELT_CACHE = local working cache OUTSIDE the repository; never written in Git):
  python acquire_gdelt.py docs       # NEW snapshot raw/<UTC>/ + raw/SNAPSHOT_MANIFEST_<UTC>.csv; master lists go to the cache
  python acquire_gdelt.py pilot [workers]   # NEW run raw/<UTC>/ filtered extracts + raw/GDELT_FILE_MANIFEST_<UTC>.csv (3 days + 3 1.0
                                     # files); downloads on `workers` connections (default 1; owner allowed 8 for the pilot);
                                     # cached zips whose sidecar SHA-256 still matches are reused, not downloaded again (resume)
  python acquire_gdelt.py summary [manifest]   # offline: pilot numbers and full-run estimate from a file manifest
  python acquire_gdelt.py verify     # offline: re-hash every stored file against its manifest, report orphans
  python acquire_gdelt.py selftest   # offline: filter logic on synthetic rows

Method (README "Acquisition (S03 phase 1 and pilot)"): plain HTTP, user agent research-data-collector, 1 s pause
between requests, no credentials, proxy or mirror. Retries only on HTTP 5xx and network errors; the run stops at the
first refusal (HTTP 401/402/403/409/429/451). Original zips stay in the cache (G3 a), each hashed (SHA-256) and
checked against the GDELT MD5; only filtered rows (filter_spec_v1.json) are written under raw/. Manifest rows are
flushed one by one as recorded, and extract rows are written in `finally`, so an interruption leaves no unlisted file.
"""
import csv, gzip, hashlib, json, os, shutil, sys, threading, time, urllib.error, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw"
SPEC_PATH = HERE / "filter_spec_v1.json"
UA = "research-data-collector"
PAUSE = 1.0
REFUSAL = {401, 402, 403, 409, 429, 451}
MASTER = {"english": "https://data.gdeltproject.org/gdeltv2/masterfilelist.txt",
          "translation": "https://data.gdeltproject.org/gdeltv2/masterfilelist-translation.txt"}
DOCS = [  # (file name, url, kind)
    ("events_index.html", "https://data.gdeltproject.org/events/index.html", "v1_file_index"),
    ("events_md5sums.txt", "https://data.gdeltproject.org/events/md5sums", "v1_file_index"),
    ("events_filesizes.txt", "https://data.gdeltproject.org/events/filesizes", "v1_file_index"),
    ("CSV.header.historical.txt", "https://www.gdeltproject.org/data/lookups/CSV.header.historical.txt", "v1_header"),
    ("CSV.header.dailyupdates.txt", "https://www.gdeltproject.org/data/lookups/CSV.header.dailyupdates.txt", "v1_header"),
    ("GDELT-Event_Codebook-V2.0.pdf", "https://data.gdeltproject.org/documentation/GDELT-Event_Codebook-V2.0.pdf", "codebook"),
    ("GDELT-Global_Knowledge_Graph_Codebook-V2.1.pdf", "https://data.gdeltproject.org/documentation/GDELT-Global_Knowledge_Graph_Codebook-V2.1.pdf", "codebook"),
    ("GDELT-Data_Format_Codebook.pdf", "http://data.gdeltproject.org/documentation/GDELT-Data_Format_Codebook.pdf", "codebook"),
    ("LOOKUP-GKGTHEMES.TXT", "https://data.gdeltproject.org/api/v2/guides/LOOKUP-GKGTHEMES.TXT", "lookup"),
    ("CAMEO.eventcodes.txt", "https://www.gdeltproject.org/data/lookups/CAMEO.eventcodes.txt", "lookup"),
    ("CAMEO.knowngroup.txt", "https://www.gdeltproject.org/data/lookups/CAMEO.knowngroup.txt", "lookup"),
    ("CAMEO.country.txt", "https://www.gdeltproject.org/data/lookups/CAMEO.country.txt", "lookup"),
    ("about.html", "https://www.gdeltproject.org/about.html", "terms"),
    ("data.html", "https://www.gdeltproject.org/data.html", "terms"),
]
DOC_COLS = "snapshot_file,url,final_url,kind,retrieved_at_utc,http_status,last_modified,bytes,sha256,status".split(",")
FILE_COLS = ("kind,source_url,feed,table,slot_utc,gdelt_size_bytes,gdelt_md5,downloaded_size_bytes,md5_match,sha256,"
             "retrieved_at_utc,http_status,download_seconds,process_seconds,uncompressed_bytes,rows_read,rows_kept,"
             "parse_errors,column_counts,time_check,note,filter_spec_sha256,extract_path,max_workers,status").split(",")
PILOT_DAYS = ["20150302", "20220315", "20261118"]
TABLES = {"export": ".export.CSV.zip", "mentions": ".mentions.CSV.zip", "gkg": ".gkg.csv.zip"}
V1_PILOT = ["1979.zip", "200601.zip", "20150218.export.CSV.zip"]
V1_BASE = "http://data.gdeltproject.org/events/"
EXTRA = "source_file,feed,component,matched_fields,matched_terms,flags,filter_version".split(",")


class Blocked(Exception):
    pass


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def stamp():
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def cache_dir():
    p = os.environ.get("WDS_GDELT_CACHE")
    if not p:
        sys.exit("set WDS_GDELT_CACHE to a working folder outside the repository")
    p = Path(p).resolve()
    if HERE.parents[2] in [p, *p.parents]:
        sys.exit("WDS_GDELT_CACHE must be outside the repository")
    p.mkdir(parents=True, exist_ok=True)
    free = shutil.disk_usage(p).free
    print(f"cache free space: {free / 1e9:.1f} GB")
    if free < 20e9:
        sys.exit("less than 20 GB free in the cache: stop")
    return p


def download(url, dest):
    """Stream url to dest; returns (http_status, final_url, last_modified, bytes, md5, sha256, seconds) or raises."""
    err = None
    for attempt in range(3):
        md5, sha, n, t0 = hashlib.md5(), hashlib.sha256(), 0, time.monotonic()
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=120) as r, open(dest, "wb") as f:
                while chunk := r.read(1 << 20):
                    f.write(chunk); md5.update(chunk); sha.update(chunk); n += len(chunk)
                res = (r.status, r.url, r.headers.get("Last-Modified", ""), n, md5.hexdigest(), sha.hexdigest(),
                       round(time.monotonic() - t0, 3))
            time.sleep(PAUSE)
            return res
        except urllib.error.HTTPError as e:
            time.sleep(PAUSE)
            if e.code in REFUSAL:
                raise Blocked(f"HTTP {e.code} {url}")
            if e.code < 500:
                return (e.code, url, "", 0, "", "", 0)
            err = f"HTTP {e.code}"
        except (urllib.error.URLError, OSError, TimeoutError) as e:
            err = f"network: {e}"
            time.sleep(PAUSE)
        time.sleep(5 * (attempt + 1))
    raise ConnectionError(f"{err} after 3 attempts: {url}")


class Manifest:
    """CSV opened in exclusive mode; each row is flushed when recorded."""

    def __init__(self, path, cols):
        self.f = path.open("x", newline="", encoding="utf-8")
        self.w = csv.DictWriter(self.f, fieldnames=cols, lineterminator="\n", restval="")
        self.w.writeheader(); self.f.flush()
        self.path, self.n, self.lock = path, 0, threading.Lock()

    def row(self, **kw):
        with self.lock:
            self.w.writerow(kw); self.f.flush(); self.n += 1

    def close(self):
        self.f.close()


def spec():
    b = SPEC_PATH.read_bytes()
    return json.loads(b), hashlib.sha256(b).hexdigest()


# ---------------------------------------------------------------- filter (bytes in, decision out)
class Filter:
    def __init__(self, s):
        f1, f2 = s["F1"], s["F2"]
        self.codes = {c.encode() for c in f1["event_codes"]}
        self.loose = {c.lstrip("0").encode() for c in f1["event_codes"]}
        self.countries = {c.encode() for c in f1["actor_countries"]}
        self.groups = {c.encode() for c in f1["known_groups"]}
        self.c1 = f1["columns_0_based"]
        self.themes = {t.encode() for t in f2["themes"]}
        self.loc = f2["location_country"].encode()
        self.c2 = f2["columns_0_based"]
        w = f2["flag_window"]
        self.win = (w["from_slot"], w["before_slot"], w["flag"])
        self.v1_last, self.v2_first = s["period"]["v1_last_file_date"], s["period"]["v2_first_slot"]
        self.version = s["filter_version"]

    def in_scope(self, feed, slot):  # D12 Q1 a: boundary by source file
        return slot[:8] <= self.v1_last if feed == "v1" else slot >= self.v2_first

    def f1(self, cols):
        """-> (matched_fields, matched_terms, code_format_mismatch) or None."""
        c = self.c1
        code = cols[c["EventCode"]]
        fields, terms = [], []
        if code in self.codes:
            act = [k for k in ("Actor1CountryCode", "Actor2CountryCode") if cols[c[k]] in self.countries]
            if act:
                fields += ["EventCode", *act]
                terms.append("a:" + "|".join(x.decode() for x in [code, *dict.fromkeys(cols[c[k]] for k in act)]))
        grp = [k for k in ("Actor1KnownGroupCode", "Actor2KnownGroupCode") if cols[c[k]] in self.groups]
        if grp:
            fields += grp
            terms.append("b:" + "|".join(x.decode() for x in dict.fromkeys(cols[c[k]] for k in grp)))
        mismatch = code not in self.codes and code.lstrip(b"0") in self.loose
        return (",".join(fields), ";".join(terms), mismatch) if fields else (None, None, mismatch)

    def f2_prefilter(self, line):  # superset of f2: every exact match contains these byte strings
        return b"#" + self.loc + b"#" in line and any(t in line for t in self.themes)

    def f2(self, cols):
        c = self.c2
        t1 = {t for t in cols[c["V1THEMES"]].split(b";") if t in self.themes}
        t2 = {b.rsplit(b",", 1)[0] for b in cols[c["V2ENHANCEDTHEMES"]].split(b";")} & self.themes
        l1 = any(b.split(b"#")[2:3] == [self.loc] for b in cols[c["V1LOCATIONS"]].split(b";"))
        l2 = any(b.split(b"#")[2:3] == [self.loc] for b in cols[c["V2ENHANCEDLOCATIONS"]].split(b";"))
        if not ((t1 or t2) and (l1 or l2)):
            return None, None
        fields = [n for n, ok in (("V1THEMES", t1), ("V2ENHANCEDTHEMES", t2), ("V1LOCATIONS", l1), ("V2ENHANCEDLOCATIONS", l2)) if ok]
        return ",".join(fields), "|".join(sorted(x.decode() for x in t1 | t2)) + ";" + self.loc.decode()

    def flag(self, slot):
        return self.win[2] if self.win[0] <= slot < self.win[1] else ""


# ---------------------------------------------------------------- docs
def docs():
    cache, st = cache_dir(), stamp()
    folder = RAW / st
    folder.mkdir(parents=True)  # fails if it exists: raw/ is never rewritten
    mcache = cache / "masterlists" / st
    mcache.mkdir(parents=True)
    m = Manifest(RAW / f"SNAPSHOT_MANIFEST_{st}.csv", DOC_COLS)
    try:
        for i, (name, url, kind) in enumerate(DOCS, 1):
            fn = f"{i:02d}_{name}"
            t = now()
            code, final, lm, n, _, sha, _ = download(url, folder / fn)
            if code != 200 or not n:
                (folder / fn).unlink(missing_ok=True)
                m.row(url=url, kind=kind, retrieved_at_utc=t, http_status=code, status=f"failed: HTTP {code}")
                continue
            m.row(snapshot_file=f"{st}/{fn}", url=url, final_url=final, kind=kind, retrieved_at_utc=t, http_status=code,
                  last_modified=lm, bytes=n, sha256=sha, status="ok")
        for feed, url in MASTER.items():
            t = now()
            code, final, lm, n, _, sha, _ = download(url, mcache / url.rsplit("/", 1)[1])
            m.row(url=url, final_url=final, kind=f"v2_master_list_{feed}", retrieved_at_utc=t, http_status=code,
                  last_modified=lm, bytes=n, sha256=sha,
                  status="cached_outside_git_pending_release_upload" if code == 200 else f"failed: HTTP {code}")
        sb = SPEC_PATH.read_bytes()
        m.row(snapshot_file="../" + SPEC_PATH.name, kind="filter_spec", retrieved_at_utc=now(), bytes=len(sb),
              sha256=hashlib.sha256(sb).hexdigest(), status="ok (written by this project, not a GDELT file)")
    except Blocked as e:
        m.row(url=str(e), kind="refusal", retrieved_at_utc=now(), status="blocked: run stopped")
        print("STOPPED, blocked:", e)
    finally:
        m.close()
        print(m.path.name, m.n, "rows")


def latest_docs():
    """Rows of the newest docs manifest, with the master lists re-hashed in the cache."""
    path = sorted(RAW.glob("SNAPSHOT_MANIFEST_*.csv"))[-1]
    rows = list(csv.DictReader(path.open(encoding="utf-8", newline="")))
    return path.stem.rsplit("_", 1)[1], rows


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while b := f.read(1 << 22):
            h.update(b)
    return h.hexdigest()


def master_index(cache, dst, rows, prefixes=None):
    """{url: (size, md5)} from the cached master lists, after checking their SHA-256 against the docs manifest."""
    idx, bare = {}, Counter()
    for feed, url in MASTER.items():
        r = next(r for r in rows if r["kind"] == f"v2_master_list_{feed}")
        p = cache / "masterlists" / dst / url.rsplit("/", 1)[1]
        if sha_file(p) != r["sha256"]:
            sys.exit(f"cached master list {p.name} does not match the docs manifest: stop")
        for line in p.open(encoding="utf-8", errors="replace"):
            parts = line.split()
            if len(parts) != 3:
                bare[feed] += 1
                continue
            name = parts[2].rsplit("/", 1)[1]
            if prefixes is None or name[:8] in prefixes:
                idx[parts[2]] = (parts[0], parts[1], feed)
    return idx, bare


def v1_index(dst, rows):
    out = {}
    for kind_name, pos in (("events_md5sums.txt", "md5"), ("events_filesizes.txt", "size")):
        r = next(r for r in rows if r["snapshot_file"].endswith(kind_name))
        for line in (RAW / r["snapshot_file"]).read_text(encoding="utf-8", errors="replace").splitlines():
            p = line.split()
            if len(p) == 2:
                out.setdefault(p[1], {})[pos] = p[0]
    return out


def v1_header_check(rows, s):
    """The F1 column positions must name the right columns in both 1.0 header files."""
    for suffix in ("CSV.header.historical.txt", "CSV.header.dailyupdates.txt"):
        r = next(r for r in rows if r["snapshot_file"].endswith(suffix))
        names = (RAW / r["snapshot_file"]).read_text(encoding="utf-8").strip().split("\t")
        for col, i in s["F1"]["columns_0_based"].items():
            if names[i].upper() != col.upper():
                sys.exit(f"1.0 header {suffix}: column {i} is {names[i]!r}, expected {col}: stop")
        print(suffix, len(names), "columns; F1 positions confirmed")


# ---------------------------------------------------------------- pilot
class Extracts:
    """One gzip extract per (table, feed, day); opened lazily on the first kept row."""

    def __init__(self, folder, st):
        self.folder, self.st, self.open_ = folder, st, {}

    def write(self, key, line, extra):
        if key not in self.open_:
            name = "_".join(key) + ".csv.gz"
            raw = open(self.folder / name, "xb")
            self.open_[key] = [gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0), raw, name, 0]
        e = self.open_[key]
        e[0].write(line + b"\t" + "\t".join(extra).encode() + b"\n")
        e[3] += 1
        return f"{self.st}/{e[2]}"

    def close(self, m, spec_sha):
        for key, (gz, raw, name, n) in self.open_.items():
            gz.close(); raw.close()
            p = self.folder / name
            m.row(kind="extract", feed=key[1], table=key[0], slot_utc=key[2], downloaded_size_bytes=p.stat().st_size,
                  sha256=sha_file(p), rows_kept=n, filter_spec_sha256=spec_sha, extract_path=f"{self.st}/{name}",
                  retrieved_at_utc=now(), status="ok")


def process(zpath, table, feed, slot, flt, kept_ids, ex, source_file):
    """Stream the single member of a GDELT zip through the filter. Returns stats dict."""
    exp = {"export": 61, "mentions": 16, "gkg": 27}.get(table)
    st = dict(rows_read=0, rows_kept=0, parse_errors=0, uncompressed_bytes=0)
    cc, tc, mism, comp_n = Counter(), Counter(), 0, Counter()
    flag = flt.flag(slot) if table == "gkg" else ""
    with zipfile.ZipFile(zpath) as z:
        members = z.namelist()
        if len(members) != 1:
            raise ValueError(f"{len(members)} members in {zpath.name}")
        with z.open(members[0]) as f:
            for line in f:
                st["rows_read"] += 1; st["uncompressed_bytes"] += len(line)
                line = line.rstrip(b"\r\n")
                n = line.count(b"\t") + 1
                cc[n] += 1
                if exp and n != exp:
                    st["parse_errors"] += 1
                    continue
                if table in ("export", "v1_events"):
                    cols = line.split(b"\t")
                    if table == "v1_events" and n not in (57, 58):
                        st["parse_errors"] += 1
                        continue
                    if table == "export":
                        tc[cols[59] == slot.encode()] += 1  # DATEADDED vs file slot
                    fields, terms, mm = flt.f1(cols)
                    mism += mm
                    if fields:
                        kept_ids.add(cols[0])
                        comp_n["F1"] += 1
                        ex.write((table, feed, slot[:8] if feed != "v1" else slot), line,
                                 [source_file, feed, "F1", fields, terms, "", flt.version])
                        st["rows_kept"] += 1
                elif table == "mentions":
                    cols = line.split(b"\t", 3)
                    tc[cols[2] == slot.encode()] += 1  # MentionTimeDate vs file slot
                    if cols[0] in kept_ids:
                        ex.write((table, feed, slot[:8]), line, [source_file, feed, "G5", "GLOBALEVENTID", cols[0].decode(), "", flt.version])
                        st["rows_kept"] += 1
                else:  # gkg
                    head = line.split(b"\t", 2)
                    tc[head[1] == slot.encode()] += 1  # V2.1DATE vs file slot (GN-004)
                    if not flt.f2_prefilter(line):
                        continue
                    fields, terms = flt.f2(line.split(b"\t"))
                    if fields:
                        comp_n[fields] += 1
                        ex.write((table, feed, slot[:8]), line, [source_file, feed, "F2", fields, terms, flag, flt.version])
                        st["rows_kept"] += 1
    st["column_counts"] = " ".join(f"{k}:{v}" for k, v in sorted(cc.items()))
    label = {"export": "DATEADDED==slot", "mentions": "MentionTimeDate==slot", "gkg": "V2.1DATE==slot"}.get(table)
    st["time_check"] = f"{label} {tc[True]}/{tc[True] + tc[False]}" if label else ""
    notes = [f"F1_code_without_leading_zero={mism}"] if mism else []
    notes += [f"{k}={v}" for k, v in sorted(comp_n.items()) if table == "gkg"]
    st["note"] = "; ".join(notes)
    return st


def cached_meta(path):
    """Sidecar of a completed download if the cached bytes still hash to it, else None (partial or altered file)."""
    meta = path.with_name(path.name + ".meta.json")
    if meta.exists() and path.exists():
        d = json.loads(meta.read_text())
        if path.stat().st_size == d["bytes"] and sha_file(path) == d["sha256"]:
            return d
    return None


def fetch_cached(url, path, stop=None):
    """Download into the cache, or reuse a verified cached file. Runs in worker threads."""
    if d := cached_meta(path):
        return d, True
    if stop is not None and stop.is_set():
        raise Blocked("not started: run stopped after a refusal")
    t = now()
    try:
        code, final, lm, n, md5, sha, sec = download(url.replace("http://", "https://", 1), path)
    except Blocked:
        if stop is not None:
            stop.set()  # every other worker stops before its next download
        raise
    d = dict(retrieved_at_utc=t, http_status=code, bytes=n, md5=md5, sha256=sha, seconds=sec, final_url=final)
    if code == 200:
        path.with_name(path.name + ".meta.json").write_text(json.dumps(d))
    return d, False


def pilot(workers=1):
    cache, st = cache_dir(), stamp()
    previous = sorted(RAW.glob("GDELT_FILE_MANIFEST_*.csv"))
    s, spec_sha = spec()
    flt = Filter(s)
    dst, rows = latest_docs()
    v1_header_check(rows, s)
    idx, _ = master_index(cache, dst, rows, set(PILOT_DAYS))
    v1 = v1_index(dst, rows)
    folder = RAW / st
    folder.mkdir(parents=True)
    zc = cache / "zips"
    zc.mkdir(exist_ok=True)
    m = Manifest(RAW / f"GDELT_FILE_MANIFEST_{st}.csv", FILE_COLS)
    ex, kept_ids, t_run = Extracts(folder, st), set(), time.monotonic()
    jobs = []
    for day in PILOT_DAYS:
        for table, suf in TABLES.items():  # export before mentions: G5 needs the F1 IDs first
            for feed in ("english", "translation"):
                for k in range(96):
                    slot = f"{day}{k // 4:02d}{k % 4 * 15:02d}00"
                    name = slot + (".translation" if feed == "translation" else "") + suf
                    jobs.append(("http://data.gdeltproject.org/gdeltv2/" + name, feed, table, slot))
    jobs += [(V1_BASE + n, "v1", "v1_events", n.split(".")[0]) for n in V1_PILOT]
    print(len(jobs), "pilot slots/files;", "docs snapshot", dst, "workers", workers, flush=True)
    stop, pool = threading.Event(), ThreadPoolExecutor(max_workers=workers)
    futs = {}
    for url, feed, table, slot in jobs:  # downloads run ahead in parallel; rows are filtered below in job order
        name = url.rsplit("/", 1)[1]
        if (name in v1 if feed == "v1" else url in idx) and flt.in_scope(feed, slot):
            futs[url] = pool.submit(fetch_cached, url, zc / name, stop)
    fresh = 0
    try:
        for i, (url, feed, table, slot) in enumerate(jobs, 1):
            name = url.rsplit("/", 1)[1]
            base = dict(source_url=url, feed=feed, table=table, slot_utc=slot, filter_spec_sha256=spec_sha)
            if feed == "v1":
                size, md5 = v1.get(name, {}).get("size", ""), v1.get(name, {}).get("md5", "")
                listed = name in v1
            else:
                size, md5, _ = idx.get(url, ("", "", ""))
                listed = url in idx
            if not listed:
                m.row(kind="source_file", **base, status="missing_in_list")
                continue
            if not flt.in_scope(feed, slot):
                m.row(kind="source_file", **base, gdelt_size_bytes=size, gdelt_md5=md5, status="excluded_with_reason: D12 Q1 boundary")
                continue
            try:
                d, reused = futs[url].result()
            except ConnectionError as e:  # 5xx/network after 3 attempts: recorded, run continues
                m.row(kind="source_file", **base, gdelt_size_bytes=size, gdelt_md5=md5, max_workers=workers, status=f"download_failed: {e}")
                continue
            fresh += 0 if reused else d["bytes"]
            row = dict(kind="source_file", **base, max_workers=workers, gdelt_size_bytes=size, gdelt_md5=md5, downloaded_size_bytes=d["bytes"],
                       sha256=d["sha256"], retrieved_at_utc=d["retrieved_at_utc"], http_status=d["http_status"],
                       download_seconds="" if reused else d["seconds"])
            if d["http_status"] != 200:
                m.row(**row, status=f"download_failed: HTTP {d['http_status']}")
                continue
            row["md5_match"] = (d["md5"] == md5) if md5 else "no_gdelt_md5"
            if str(d["bytes"]) != str(size) and size:
                row["note"] = f"size differs from list ({size})"
            if md5 and d["md5"] != md5:
                m.row(**row, status="md5_mismatch: not filtered")
                continue
            t0 = time.monotonic()
            try:
                stt = process(zc / name, table, feed, slot, flt, kept_ids, ex, name)
            except (zipfile.BadZipFile, ValueError) as e:
                m.row(**row, status=f"parse_failed: {e}")
                continue
            row.update(stt, process_seconds=round(time.monotonic() - t0, 3),
                       note="; ".join(x for x in (row.get("note", ""), stt["note"]) if x))
            row["extract_path"] = f"{st}/{table}_{feed}_{slot[:8] if feed != 'v1' else slot}.csv.gz" if stt["rows_kept"] else ""
            m.row(**row, status="ok (cache reused)" if reused else "ok")
            if i % 50 == 0:
                print(i, "/", len(jobs), name, now(), f"{time.monotonic() - t_run:.0f}s", flush=True)
    except Blocked as e:
        stop.set()
        m.row(kind="refusal", source_url=str(e), retrieved_at_utc=now(), status="blocked: run stopped")
        print("STOPPED, blocked:", e)
    finally:  # extracts are closed, hashed and listed even after an interruption
        stop.set()
        pool.shutdown(wait=True, cancel_futures=True)
        wall = time.monotonic() - t_run
        m.row(kind="run", retrieved_at_utc=now(), max_workers=workers, downloaded_size_bytes=fresh,
              download_seconds=round(wall, 1), filter_spec_sha256=spec_sha, status="run_end",
              note=f"fresh bytes over run wall time = {fresh / 1e6 / max(wall, 1e-9):.3f} MB/s with {workers} connections; "
                   f"earlier manifests in raw/: {', '.join(p.name for p in previous) or 'none'} (their cached zips are reused)")
        ex.close(m, spec_sha)
        m.close()
        print(m.path.name, m.n, "rows; wall", round(time.monotonic() - t_run), "s", flush=True)
    summary(m.path)


# ---------------------------------------------------------------- summary and estimate
def summary(path=None):
    path = Path(path) if path else sorted(RAW.glob("GDELT_FILE_MANIFEST_*.csv"))[-1]
    rows = list(csv.DictReader(path.open(encoding="utf-8", newline="")))
    src = [r for r in rows if r["kind"] == "source_file"]
    print("manifest", path.name, "| status:", dict(Counter(r["status"].split(":")[0] for r in src)))
    agg = defaultdict(Counter)
    for r in src:
        if r["status"].startswith("ok"):
            k = (r["table"], r["feed"], r["slot_utc"][:8] if r["feed"] != "v1" else r["slot_utc"])
            for f in ("downloaded_size_bytes", "uncompressed_bytes", "rows_read", "rows_kept", "parse_errors"):
                agg[k][f] += int(r[f] or 0)
            agg[k]["files"] += 1
            agg[k]["dl_s"] += float(r["download_seconds"] or 0)
            agg[k]["proc_s"] += float(r["process_seconds"] or 0)
        else:
            agg[(r["table"], r["feed"], r["slot_utc"][:8])][r["status"].split(":")[0]] += 1
    print("table\tfeed\tday\tfiles\tmissing\tMB_zip\tMB_raw\trows_read\trows_kept\tparse_err")
    for k in sorted(agg):
        a = agg[k]
        print(*k, a["files"], a["missing_in_list"], round(a["downloaded_size_bytes"] / 1e6, 1),
              round(a["uncompressed_bytes"] / 1e6, 1), a["rows_read"], a["rows_kept"], a["parse_errors"], sep="\t")
    tot_b = sum(int(r["downloaded_size_bytes"] or 0) for r in src if r["download_seconds"])
    tot_s = sum(float(r["download_seconds"] or 0) for r in src)
    proc = sum(float(r["process_seconds"] or 0) for r in src)
    n_dl = sum(1 for r in src if r["download_seconds"])
    print(f"fresh downloads: {n_dl} files, {tot_b / 1e9:.3f} GB in {tot_s:.0f} s transfer time "
          f"({tot_b / 1e6 / max(tot_s, 1e-9):.1f} MB/s), processing {proc:.0f} s, pause {PAUSE} s per request")
    ex = [r for r in rows if r["kind"] == "extract"]
    print("extracts:", len(ex), "files,", sum(int(r["rows_kept"]) for r in ex), "rows,",
          sum(int(r["downloaded_size_bytes"]) for r in ex), "bytes")
    # F2 matched fields and time checks, read back from the manifest notes
    f2 = Counter()
    for r in src:
        if r["table"] == "gkg":
            for part in r["note"].split("; "):
                if part.startswith("V1") or part.startswith("V2"):
                    k, v = part.rsplit("=", 1)
                    f2[k] += int(v)
    th = Counter(); lo = Counter()
    for k, v in f2.items():
        fs = set(k.split(","))
        th[("V1" if "V1THEMES" in fs else "") + ("+V2" if "V2ENHANCEDTHEMES" in fs else "")] += v
        lo[("V1" if "V1LOCATIONS" in fs else "") + ("+V2" if "V2ENHANCEDLOCATIONS" in fs else "")] += v
    print("F2 rows by theme field:", dict(th), "| by location field:", dict(lo))
    for table in ("export", "mentions", "gkg"):
        num = den = 0
        for r in src:
            if r["table"] == table and r["time_check"]:
                a, b = r["time_check"].split()[1].split("/")
                num, den = num + int(a), den + int(b)
        print(f"time check {table}: {num}/{den} rows equal to the file slot")
    cols = Counter()
    for r in src:
        cols[(r["table"], r["column_counts"].split(":")[0] if r["column_counts"] else "")] += 1
    print("column counts (first value per file):", dict(cols))
    mism = [r["note"] for r in src if "leading_zero" in r["note"]]
    print("F1 code format mismatches:", mism or "none")
    return rows


def estimate():
    """Full-run estimate from the pilot (3 days) scaled by the master-list bytes in scope. An ESTIMATE, not data."""
    cache = cache_dir()
    s, _ = spec()
    flt = Filter(s)
    dst, drows = latest_docs()
    idx, bare = master_index(cache, dst, drows)
    rows = summary()
    src = [r for r in rows if r["kind"] == "source_file" and r["status"].startswith("ok")]
    full = defaultdict(lambda: [0, 0])
    for url, (size, _, feed) in idx.items():
        name = url.rsplit("/", 1)[1]
        slot = name[:14]
        table = next((t for t, suf in TABLES.items() if name.endswith(suf)), None)
        if table and flt.in_scope(feed, slot):
            full[(table, feed)][0] += int(size); full[(table, feed)][1] += 1
    v1 = v1_index(dst, drows)
    for name, d in v1.items():
        stem = name.split(".")[0]
        if name.endswith(".zip") and stem.isdigit() and flt.in_scope("v1", stem):
            full[("v1_events", "v1")][0] += int(d.get("size", 0)); full[("v1_events", "v1")][1] += 1
    tot_b = sum(int(r["downloaded_size_bytes"] or 0) for r in src if r["download_seconds"])
    tot_s = sum(float(r["download_seconds"] or 0) for r in src)
    proc_rate = sum(int(r["downloaded_size_bytes"] or 0) for r in src) / max(sum(float(r["process_seconds"] or 0) for r in src), 1e-9)
    mbps = tot_b / max(tot_s, 1e-9)
    run = [r for r in rows if r["kind"] == "run"]
    if run:  # parallel run: end-to-end rate over the run wall time, not the per-connection rate
        mbps = int(run[-1]["downloaded_size_bytes"]) / float(run[-1]["download_seconds"])
        print("rate basis: run row,", run[-1]["note"])
    print("bare-URL lines (GN-005):", dict(bare))
    print("ESTIMATE from 3 pilot days (not a measurement): table feed | files | GB in scope | kept rows | transfer h | process h | pause h")
    for (table, feed), (b, n) in sorted(full.items()):
        pb = sum(int(r["downloaded_size_bytes"]) for r in src if r["table"] == table and r["feed"] == feed)
        pk = sum(int(r["rows_kept"] or 0) for r in src if r["table"] == table and r["feed"] == feed)
        kept = pk / pb * b if pb else float("nan")
        print(table, feed, n, round(b / 1e9, 1), round(kept), round(b / mbps / 3600, 1), round(b / proc_rate / 3600, 1),
              round(n * PAUSE / 3600, 1), sep=" | ")
    print(f"basis: transfer {mbps / 1e6:.1f} MB/s, processing {proc_rate / 1e6:.1f} MB/s (compressed bytes)")


# ---------------------------------------------------------------- verify and selftest
def verify():
    bad = 0
    listed = set()
    for mpath in sorted(RAW.glob("SNAPSHOT_MANIFEST_*.csv")) + sorted(RAW.glob("GDELT_FILE_MANIFEST_*.csv")):
        rows = list(csv.DictReader(mpath.open(encoding="utf-8", newline="")))
        n_ok = 0
        for r in rows:
            rel = r.get("snapshot_file") or (r["extract_path"] if r.get("kind") == "extract" else "")
            if not rel:
                continue
            p = (RAW / rel).resolve()
            size = r.get("bytes") or r.get("downloaded_size_bytes")
            if not p.exists() or sha_file(p) != r["sha256"] or p.stat().st_size != int(size):
                print("MISMATCH", mpath.name, rel); bad += 1
            else:
                n_ok += 1
            listed.add(p)
        print(f"{mpath.name}: rows={len(rows)} stored files re-hashed ok={n_ok}")
    orphans = [p for p in RAW.rglob("*") if p.is_file() and p.resolve() not in listed and not p.name.startswith(("SNAPSHOT_MANIFEST_", "GDELT_FILE_MANIFEST_"))]
    for p in orphans:
        print("ORPHAN", p.relative_to(RAW))
    bad += len(orphans)
    print("VERIFY", "PASS" if bad == 0 else f"FAIL ({bad})")
    return bad


def selftest():
    s, _ = spec()
    flt = Filter(s)

    def ev(code, a1="", a2="", g1="", g2=""):
        c = [b""] * 61
        c[0], c[7], c[8], c[17], c[18], c[26] = b"1", a1.encode(), g1.encode(), a2.encode(), g2.encode(), code.encode()
        return c

    assert flt.f1(ev("163", a1="RUS"))[:2] == ("EventCode,Actor1CountryCode", "a:163|RUS")          # F1 match
    assert flt.f1(ev("163", a1="USA", a2="FRA"))[0] is None                                         # F1 non-match
    assert flt.f1(ev("0254", a2="IRN"))[0] == "EventCode,Actor2CountryCode"                        # leading zero kept
    assert flt.f1(ev("254", a2="IRN")) == (None, None, True)                                        # no zero: no match, counted
    assert flt.f1(ev("040", g2="OPC"))[:2] == ("Actor2KnownGroupCode", "b:OPC")                    # known group, any code
    assert flt.f1(ev("1630", a1="RUS"))[0] is None

    def gkg(v1t="", v2t="", v1l="", v2l=""):
        c = [b""] * 27
        c[7], c[8], c[9], c[10] = v1t.encode(), v2t.encode(), v1l.encode(), v2l.encode()
        return c

    v1only = gkg(v1t="TAX_FNCACT;FUELPRICES;", v1l="1#Italy#IT#IT##42.8333#12.8333#IT")
    v2only = gkg(v2t="ECON_OILPRICE,120;TAX_FNCACT,5", v2l="4#Rome, Lazio, Italy#IT#IT07#58091#41.9#12.5#-126693#300")
    assert flt.f2(v1only) == ("V1THEMES,V1LOCATIONS", "FUELPRICES;IT")                              # F2 V1-only match
    assert flt.f2(v2only) == ("V2ENHANCEDTHEMES,V2ENHANCEDLOCATIONS", "ECON_OILPRICE;IT")            # F2 V2-only match
    assert flt.f2(gkg(v1t="ECON_OILPRICES", v1l="1#Italy#IT#IT##1#2#IT"))[0] is None                 # exact theme only
    assert flt.f2(gkg(v1t="FUELPRICES", v1l="1#France#FR#FR##1#2#FR;4#Itzehoe#GM#GM10##1#2#-1"))[0] is None
    for c in (v1only, v2only):
        assert flt.f2_prefilter(b"\t".join(c))
    assert flt.flag("20150225000000") == "GN-002" and flt.flag("20150301120000") == ""
    assert not flt.in_scope("english", "20150218234500") and flt.in_scope("translation", "20150219000000")
    assert flt.in_scope("v1", "20150218") and not flt.in_scope("v1", "20150219") and flt.in_scope("v1", "1979")
    # resume: a completed cached download is reused, a partial or altered one is not
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        z = Path(td) / "x.zip"
        z.write_bytes(b"abc")
        z.with_name("x.zip.meta.json").write_text(json.dumps({"bytes": 3, "sha256": hashlib.sha256(b"abc").hexdigest()}))
        assert cached_meta(z) and fetch_cached("unused", z)[1] is True
        z.write_bytes(b"ab")
        assert cached_meta(z) is None
    # concurrency: futures finish out of order, rows are consumed in job order
    with ThreadPoolExecutor(max_workers=8) as pool:
        futs = [pool.submit(lambda i: (time.sleep(0.02 * (8 - i)), i)[1], i) for i in range(8)]
        assert [f.result() for f in futs] == list(range(8))
    print("SELFTEST PASS")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "summary":
        summary(sys.argv[2] if len(sys.argv) > 2 else None)
    elif cmd == "verify":
        sys.exit(1 if verify() else 0)
    else:
        {"docs": docs, "pilot": lambda: pilot(int(sys.argv[2]) if len(sys.argv) > 2 else 1), "estimate": estimate,
         "selftest": selftest}[cmd]()
