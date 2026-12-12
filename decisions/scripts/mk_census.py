"""Descriptive census of the MK decision list (tables/mk_decisions.csv).

Writes tables/mk_census.json, read by the census page at /mk/.
Optional: --drive <file list> adds coverage of the full decision set on the
research Drive (one file name per line, plus size after a tab).
"""
import argparse, collections, csv, json, os, re, urllib.parse

csv.field_size_limit(10**9)

TYPES = {
    "PUU": "Judicial review of statutes (PUU)",
    "PHPKADA": "Regional election disputes (Pilkada)",
    "PHPU": "General election disputes (PHPU)",
    "SKLN": "Disputes between state institutions (SKLN)",
}

# Chief Justice terms (start dates). Source: mkri.id.
CJ = [
    ("2003-08-19", "Jimly Asshiddiqie"),
    ("2008-08-19", "Mahfud MD"),
    ("2013-04-03", "Akil Mochtar"),
    ("2013-11-01", "Hamdan Zoelva"),
    ("2015-01-12", "Arief Hidayat"),
    ("2018-04-02", "Anwar Usman"),
    ("2023-11-09", "Suhartoyo"),
]


def outcome(s):
    s = s.strip()
    if s.startswith(("Mengabulkan", "Dikabulkan")):
        return "Granted in whole or part"
    if s.startswith(("Menolak", "Ditolak")):
        return "Rejected"
    if s == "Tidak Dapat Diterima":
        return "Not admissible"
    if s == "Ditarik Kembali":
        return "Withdrawn"
    if s == "Gugur":
        return "Lapsed"
    if s == "Tidak Berwenang":
        return "No jurisdiction"
    if s.startswith("Sela"):
        return "Interim ruling"
    return "Not recorded"


def chief(d):
    name = CJ[0][1]
    for start, n in CJ:
        if d >= start:
            name = n
    return name


LAW = re.compile(r"Undang-Undang\s+(?:Nomor|No\.?)\s*(\d+)\s+Tahun\s+(\d{4})(?:\s+tentang\s+(.+?))?(?=\s+(?:sebagaimana|terhadap|dan Undang|,)|$)", re.I)


def law(p):
    m = LAW.search(p)
    if not m:
        return None
    t = (m.group(3) or "").strip().rstrip(".")
    t = re.split(r"\s+(?:sebagaimana|terhadap)\b", t)[0]
    return f"UU {m.group(1)}/{m.group(2)}", t[:90]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default="../tables/mk_decisions.csv")
    ap.add_argument("--drive")
    ap.add_argument("--inventory", default="../tables/mk_drive_inventory.json")
    ap.add_argument("--out", default="../tables/mk_census.json")
    ap.add_argument("--missing-out", default="../tables/mk_drive_missing.csv")
    a = ap.parse_args()
    rows = list(csv.DictReader(open(a.csv, encoding="utf-8")))
    for r in rows:
        r["year"] = int(r["date"][:4])
        r["out"] = outcome(r["status"])
        r["cj"] = chief(r["date"][:10])
        r["file"] = urllib.parse.unquote(os.path.basename(r["supporting_file"])).strip()

    years = list(range(min(r["year"] for r in rows), max(r["year"] for r in rows) + 1))
    by_year = {t: [sum(1 for r in rows if r["jenisnya"] == t and r["year"] == y) for y in years] for t in TYPES}
    outs = ["Granted in whole or part", "Rejected", "Not admissible", "Withdrawn", "Lapsed",
            "No jurisdiction", "Interim ruling", "Not recorded"]
    by_out = {t: {o: sum(1 for r in rows if r["jenisnya"] == t and r["out"] == o) for o in outs} for t in TYPES}
    puu = [r for r in rows if r["jenisnya"] == "PUU"]
    puu_year_out = {o: [sum(1 for r in puu if r["year"] == y and r["out"] == o) for y in years] for o in outs}
    cj = []
    for i, (start, n) in enumerate(CJ):
        end = CJ[i + 1][0] if i + 1 < len(CJ) else None
        sel = [r for r in rows if r["cj"] == n]
        p = [r for r in sel if r["jenisnya"] == "PUU"]
        decided = [r for r in p if r["out"] in ("Granted in whole or part", "Rejected", "Not admissible")]
        g = sum(1 for r in decided if r["out"] == "Granted in whole or part")
        cj.append({"name": n, "start": start, "end": end, "total": len(sel),
                   "types": {t: sum(1 for r in sel if r["jenisnya"] == t) for t in TYPES},
                   "puu": len(p), "puu_granted": g, "puu_decided": len(decided)})
    laws = collections.Counter()
    titles = {}
    for r in puu:
        l = law(r["pokok_perkara"])
        if l:
            laws[l[0]] += 1
            titles.setdefault(l[0], l[1])
    review = collections.Counter(
        "Formal review (formil)" if "formil" in r["pokok_perkara"].lower()
        else "Substantive review (materiil)" if "materi" in r["pokok_perkara"].lower()
        else "Not stated" for r in puu)
    files = collections.Counter(r["file"] for r in rows)
    shared = sum(c for c in files.values() if c > 1)
    census = {
        "collected": "2026-11-17",
        "total": len(rows), "first": min(r["date"][:10] for r in rows), "last": max(r["date"][:10] for r in rows),
        "types": {t: {"label": TYPES[t], "n": sum(1 for r in rows if r["jenisnya"] == t)} for t in TYPES},
        "years": years, "by_year": by_year, "outcomes": outs, "by_out": by_out, "puu_year_out": puu_year_out,
        "cj": cj, "laws": [{"law": k, "title": titles[k], "n": v} for k, v in laws.most_common(15)],
        "laws_distinct": len(laws), "puu_with_law": sum(laws.values()),
        "review": dict(review),
        "pdf_unique": len(files), "pdf_shared_rows": shared,
    }
    if a.drive:
        census["drive"] = drive(a.drive, rows, a.missing_out)
    elif os.path.exists(a.inventory):
        census["drive"] = inventory(a.inventory, rows, a.missing_out)
    json.dump(census, open(a.out, "w"), ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in census.items() if k in ("total", "drive")}, indent=1)[:3000])


def norm(s):
    s = s.lower().strip()
    for p in ("putusan_sidang_", "putusan_"):
        if s.startswith(p):
            s = s[len(p):]
    return re.sub(r"\s+", " ", s)


def drive(path, rows, missing_out):
    names, size = [], 0
    for line in open(path, encoding="utf-8"):
        line = line.rstrip("\n")
        if not line:
            continue
        n, _, s = line.partition("\t")
        names.append(n)
        size += float(s or 0)
    junk = [n for n in names if n.startswith("._")]
    real = [n for n in names if not n.startswith("._")]
    ext = collections.Counter((os.path.splitext(n)[1].lower() or "(none)") for n in real)
    dn = collections.Counter(norm(n) for n in real)
    dupes = sum(c - 1 for c in dn.values() if c > 1)
    have = set(dn)
    listed = set()
    miss = []
    per = {t: {"listed": 0, "have": 0} for t in TYPES}
    per_year = collections.defaultdict(lambda: [0, 0])
    for r in rows:
        k = norm(r["file"])
        listed.add(k)
        ok = k in have
        per[r["jenisnya"]]["listed"] += 1
        per[r["jenisnya"]]["have"] += ok
        per_year[r["year"]][0] += 1
        per_year[r["year"]][1] += ok
        if not ok:
            miss.append(r)
    extra = [n for n in real if norm(n) not in listed]
    eng = [n for n in extra if "_eng_" in n.lower() or n.lower().startswith("eng_")]
    sela = [n for n in extra if "sela" in n.lower()]
    with open(missing_out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["putusancode", "jenisnya", "no_perkara", "date", "status", "file"])
        for r in miss:
            w.writerow([r["putusancode"], r["jenisnya"], r["no_perkara"], r["date"][:10], r["status"], r["file"]])
    return {"files": len(names), "pdf": len(real), "junk": len(junk), "ext": dict(ext), "gb": round(size / 1e9, 2),
            "duplicates": dupes, "per_type": per,
            "per_year": {y: per_year[y] for y in sorted(per_year)},
            "matched": len(rows) - len(miss), "missing": len(miss),
            "extra": len(extra), "extra_english": len(eng), "extra_interim": len(sela),
            "extra_other": len(extra) - len(eng) - len(sela)}


def inventory(path, rows, missing_out):
    """Coverage from an inventory read in the browser (see README)."""
    inv = json.load(open(path))
    miss = set(inv["missing_codes"])
    per = {t: {"listed": 0, "have": 0} for t in TYPES}
    per_year = collections.defaultdict(lambda: [0, 0])
    with open(missing_out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["putusancode", "jenisnya", "no_perkara", "date", "status", "file"])
        for r in rows:
            ok = r["putusancode"] not in miss
            per[r["jenisnya"]]["listed"] += 1
            per[r["jenisnya"]]["have"] += ok
            per_year[r["year"]][0] += 1
            per_year[r["year"]][1] += ok
            if not ok:
                w.writerow([r["putusancode"], r["jenisnya"], r["no_perkara"], r["date"][:10], r["status"], r["file"]])
    out = {k: v for k, v in inv.items() if k not in ("missing_codes", "note")}
    out.update(per_type=per, per_year={y: per_year[y] for y in sorted(per_year)},
               matched=len(rows) - len(miss), missing=len(miss))
    return out


if __name__ == "__main__":
    main()
