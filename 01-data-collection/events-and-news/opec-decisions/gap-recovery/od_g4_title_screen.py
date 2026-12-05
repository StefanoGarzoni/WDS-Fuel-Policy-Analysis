"""Post-S09 P03 (OD-G4): screen the listing releases known by title only for missed production decisions (offline).

usage: python -I od_g4_title_screen.py [selftest]
Input: ../processed/s04_listing_items.csv (committed, titles and URLs only; D19: no release text is read or copied).
Output: od_g4_title_screen.csv, one row per release with an empty selected_series: rule hit, decision and reason.
A title hit is a lead for the owner's manual save (D2), not evidence of a decision; titles are kept verbatim.
"""
import csv, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC, OUT = HERE.parent / "processed" / "s04_listing_items.csv", HERE / "od_g4_title_screen.csv"
# Wording of a production decision or of supply action (O1 decision series), checked before the exclusions below
DECISION = (r"production|output|quota|ceiling|\bcuts?\b|adjust|supply (?:measure|management)|market[- ]stabili[sz]ation"
            r"|\bagree|decision|decides|resolution|communiqu|extraordinary meeting|meeting of the (?:opec )?conference|conference concludes"
            r"|ministerial meeting|non-opec|opec\+|declaration of cooperation|voluntary|compensat|overproduc|conformity|recommends"
            r"|jmmc|monitoring committee")
# Supply or price statements with no decision wording: lower-priority leads (a statement may announce supply action)
REVIEW = (r"suppl(?:y|ies)|measures|oil prices?|price (?:development|rise)|statement by (?:the )?opec conference president"
          r"|further consultations|market stability|stabili[sz]e")
# Non-decision wording (O1: listed by title, not saved): speeches, publications, dialogues, visits, events, notices
NOT_DECISION = (r"opening address|address to|speech|keynote|remarks|annual (?:report|statistical bulletin)|world oil outlook"
                r"|bulletin|momr|monthly oil market report|energy dialogue|dialogue|workshop|symposium|seminar|roundtable"
                r"|visit|receives|condolence|award|anniversary|quiz|logo|exhibition|journalism|publication|moves to"
                r"|to hold|re-?scheduled|postpone|fund|scholarship|internship|vacanc|technical meeting|webinar|podcast"
                r"|launch|honou?r|meets|press conference|interview|students|book|museum|film|turns \w+|reaches \w+ years|marks")


def classify(title):
    t = title.lower()
    d, n = re.search(DECISION, t), re.search(NOT_DECISION, t)
    if d and not n:
        return "candidate", f"decision wording '{d[0]}'"
    if d and n:
        return "excluded", f"decision wording '{d[0]}' inside non-decision wording '{n[0]}' (speech, announcement or event)"
    if n:
        return "excluded", f"non-decision wording '{n[0]}'"
    r = re.search(REVIEW, t)
    if r:
        return "review", f"supply or price statement wording '{r[0]}'"
    return "excluded", "no decision wording in the title"


def main():
    rows = [r for r in csv.DictReader(SRC.open(encoding="utf-8")) if not r["selected_series"]]
    out = []
    for r in rows:
        dec, why = classify(r["title"])
        out.append(dict(published_date=r["published_date"], title=r["title"], url=r["url"], screen=dec, reason=why,
                        source_snapshot_sha256=r["source_snapshot_sha256"]))
    out.sort(key=lambda r: (r["published_date"], r["url"]))
    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(out)
    print(f"{len(out)} title-only releases; candidates {sum(r['screen'] == 'candidate' for r in out)}; review {sum(r['screen'] == 'review' for r in out)}")


def selftest():
    assert classify("OPEC and Russia in talks on second-quarter market-stabilization measures")[0] == "candidate"
    assert classify("Opening address to the 122nd (Extraordinary) Meeting of the OPEC Conference")[0] == "excluded"
    assert classify("OPEC releases Annual Statistical Bulletin 2002")[0] == "excluded"
    assert classify("OPEC clarifies news report on 2mb/d production increase")[0] == "candidate"
    assert classify("OPEC Statement on Iraq")[1] == "no decision wording in the title"
    assert classify("OPEC reassures market of adequate supplies")[0] == "review"
    assert classify("Historic Vienna Agreement turns eight")[0] == "excluded"
    assert classify("Kazakhstan conveys its full commitment to compensate for overproduced volumes")[0] == "candidate"
    print("SELFTEST PASS")


if __name__ == "__main__":
    selftest() if sys.argv[1:] == ["selftest"] else main()
