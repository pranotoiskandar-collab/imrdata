# Court decisions: international norms in Indonesian judicial reasoning

Corpus of Indonesian court decisions, collected to study how domestic legal reasoning takes up (or leaves out) international norms.

## Sources

| Source | Status | Script |
|---|---|---|
| Constitutional Court (MK), www.mkri.id | open; crawled first | `scripts/mk_crawl.py` |
| Supreme Court Direktori Putusan (putusan3.mahkamahagung.go.id) | blocked (403) outside Indonesia; robots.txt disallows by default; access to be requested from the MA | none yet |
| SIPP (court dockets) | captcha or bot challenge on most courts; dockets only, no reasoning | not planned |

Assessment of every repository (17 Nov 2026): https://claude.ai/artifact/K9pRJRVL4ryuzh2yzN2wuv

## MK decisions

`tables/mk_decisions.csv` was collected on 17 Nov 2026: **5,207 decisions** (the site listed 5,208; one moved between pages during collection), 2003-11-14 to 2026-11-12. PUU 2,608 · PHPKADA 1,570 · PHPU 998 · SKLN 31. Every row has a PDF link; one row has an empty `amar_putusan`, and a few PHPU rows carry very long rulings (up to ~300,000 characters), so raise Python's `csv.field_size_limit` when reading it.

**How it was collected.** www.mkri.id answers scripted clients with HTTP 403 (tested once from a Mac with this script's user agent; the script stops on 403/429 and does not retry). The list was therefore read in the Claude desktop app's browser, one page of 100 every 10 seconds, with the same parsing logic as `scripts/mk_crawl.py`. The script is kept for when MK grants access (a request for a bulk export was drafted the same day).

```
cd decisions/scripts
python3 mk_crawl.py list --out ../tables/mk_decisions.csv          # ~53 requests, 5 s apart
python3 mk_crawl.py pdfs --csv ../tables/mk_decisions.csv --dir ~/imrdata-private/mk_pdf --limit 20
```

- `tables/mk_decisions.csv`: one row per decision: `putusancode` (MK's id), `jenisnya` (PUU, SKLN, PHPU, PHPKADA), `no_perkara`, `date`, `status` (type of ruling), `pokok_perkara`, `pemohon`, `keywords`, `amar_putusan`, `supporting_file` (PDF URL).
- PDFs are public but large (about 0.4 MB each, ~2 GB in all), so they stay outside git, in the private folder, as with the Scopus exports in `../review`.
- The crawler identifies itself, waits 5 seconds between requests, and only reads paths that robots.txt allows. It reads the public list pages, not any internal API.

## Census page (data.ijicl.org/mk/)

`mk/index.html` is a descriptive census of the MK list: decisions per year and kind of case, outcomes, judicial review success rate, Chief Justice terms and the statutes challenged most often. Rebuild it after updating the list:

```
cd decisions/scripts
python3 mk_census.py      # writes ../tables/mk_census.json and ../tables/mk_drive_missing.csv
python3 -c "import json;d=open('../tables/mk_census.json').read();t=open('mk_census_page.html').read().replace('__DATA__',d);open('../../mk/index.html','w').write(t)"
```

`tables/mk_drive_inventory.json` records, as aggregates only, the full decision set the Court supplied in December 2026 (5,906 PDFs, 5.38 GB, held privately on Google Drive). File names were read in the browser on 12 Dec 2026 and matched to `mk_decisions.csv` by file name (the Drive names equal the PDF names in `supporting_file`, sometimes with a `putusan_sidang_` prefix). 5,198 of 5,207 listed decisions are in the set; the 9 not found are listed in `tables/mk_drive_missing.csv`.
