"""Build DOWNLOAD_LIST.html, a local work page for the owner's manual saving (D2 a, D19). No network access.

usage: python -I make_download_page.py
Each row has the release link (opened by the owner in a normal browser), the file name to paste into
"Save page as… Web page, HTML only", a copy button and a done box kept in the browser's localStorage.
"""
import csv, html
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC, OUT = HERE / "DOWNLOAD_LIST_20261204.csv", HERE / "DOWNLOAD_LIST.html"

rows = list(csv.DictReader(SRC.open(encoding="utf-8")))
e = html.escape
body = "\n".join(
    f'<tr id="r{r["n"]}"><td>{r["n"]}</td><td>{e(r["date"])}</td><td>{e(r["series"])}</td>'
    f'<td><a href="{e(r["url"])}" target="_blank" rel="noopener">{e(r["title"])}</a></td>'
    f'<td><code>{e(r["save_as"])}</code> <button onclick="cp(this,\'{e(r["save_as"])}\')">copy</button></td>'
    f'<td><input type="checkbox" data-k="{e(r["save_as"])}"></td></tr>'
    for r in rows)
OUT.write_text(f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>OPEC decisions: manual save list</title>
<style>body{{font:14px system-ui;margin:1rem}}table{{border-collapse:collapse;width:100%}}td,th{{border-bottom:1px solid #ddd;padding:4px;text-align:left;vertical-align:top}}
tr.done{{opacity:.45}}code{{font-size:12px}}#c{{position:sticky;top:0;background:#fff;padding:6px 0}}</style></head><body>
<h1>OPEC decisions: manual save list ({len(rows)} releases)</h1>
<p>For each row: open the link, press Ctrl+S, choose <b>Web page, HTML only</b>, paste the copied name, save into the
current <code>raw/&lt;UTC timestamp&gt;/</code> folder, tick the box. Linked production-table PDFs: download as is into the same folder.
On a captcha or refusal page: stop. Then run <code>python -I check_saved_files.py</code>.</p>
<div id="c">Done: <span id="n">0</span> / {len(rows)}</div>
<table><tr><th>#</th><th>Date</th><th>Series</th><th>Release</th><th>Save as</th><th>Done</th></tr>
{body}
</table>
<script>
function cp(b,t){{navigator.clipboard.writeText(t);b.textContent='copied';setTimeout(()=>b.textContent='copy',900)}}
const boxes=[...document.querySelectorAll('input[type=checkbox]')];
function upd(){{let n=0;boxes.forEach(x=>{{x.closest('tr').classList.toggle('done',x.checked);n+=x.checked}});document.getElementById('n').textContent=n}}
boxes.forEach(x=>{{x.checked=localStorage.getItem('opec:'+x.dataset.k)==='1';x.onchange=()=>{{localStorage.setItem('opec:'+x.dataset.k,x.checked?'1':'0');upd()}}}});upd();
</script></body></html>
""", encoding="utf-8")
print(OUT.name, len(rows), "rows")
