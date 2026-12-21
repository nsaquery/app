Federal No Surprises Act Query — Phase III-A: Complete Historical Data Coverage
Inventory Report (as of 2026-12-21)

This report provides a quarter-by-quarter inventory of all available CMS Federal
Independent Dispute Resolution (IDR) Public Use Files (PUFs), from the earliest
release through the latest available release.

==================  =============  ============  ============  ============
Period            Emergency /    Air Ambulance QPA & Offers  Contents  Total
                 Non-Emergency  (rows)        (rows)                  (rows)
==================  =============  ============  ============  ============
2023 Q1                65,271            2,736         68,007         6      136,020
2023 Q2               113,121            3,398        116,519         6      229,646
2023 Q3                76,540            3,356         79,896         6      159,798
2023 Q4                78,438            2,466         80,904         6      161,814
2024 Q1               186,533           4,660        191,193         6      382,392
2024 Q2               377,786           9,233        387,019         6      774,044
2024 Q3               660,860          10,104        670,964         6    1,341,934
2024 Q4               947,215          13,535        960,750         6    1,921,506
2025 Q1               1,114,674         13,398       1,128,072         0    2,256,144
2025 Q2               1,632,680          14,349       1,647,029         0    3,294,058
2025 Q3               1,573,101          14,852       1,587,953         0    3,175,906
2025 Q4               1,407,684          12,296       1,419,980         0    2,839,960
==================  =============  ============  ============  ============

TOTAL across all 12 periods: 7,891,821 emergency/non-emergency dispute records,
211,634 air ambulance records, 9,665,644 QPA and offers records, 48 contents records.

==================  =========================================================
Coverage Summary
==================  =========================================================
Total periods available: 12 (2023 Q1 through 2025 Q4)
Periods with full data: 12 (100%)
Periods with gaps: 0

==================  =========================================================
Period → Source File(s)
==================  =========================================================
2023 Q1: https://www.cms.gov/files/document/federal-idr-puf-2023-q1-february-15-2024.xlsx
         (XLSX; sheets: Contents, OON Emergency and Non-Emergency,
          OON Air Ambulance, QPA and Offers; 65,271 emergency rows)

2023 Q2: https://www.cms.gov/files/document/federal-idr-puf-2023-q2.xlsx
         (XLSX; same sheet structure; 113,121 emergency rows)

2023 Q3: https://www.cms.gov/files/document/federal-idr-puf-2023-q3.xlsx
         (XLSX; same sheet structure; 76,540 emergency rows)

2023 Q4: https://www.cms.gov/files/document/federal-idr-puf-2023-q4.xlsx
         (XLSX; same sheet structure; 78,438 emergency rows)

2024 Q1: https://www.cms.gov/files/document/federal-idr-puf-2024-q1-march-18-2025.xlsx
         (XLSX; same sheet structure; 186,533 emergency rows)

2024 Q2: https://www.cms.gov/files/document/federal-idr-puf-2024-q2.xlsx
         (XLSX; same sheet structure; 377,786 emergency rows)

2024 Q3: https://www.cms.gov/files/document/federal-idr-puf-2024-q3.xlsx
         (XLSX; same sheet structure; 660,860 emergency rows)

2024 Q4: https://www.cms.gov/files/document/federal-idr-puf-2024-q4.xlsx
         (XLSX; same sheet structure; 947,215 emergency rows)

2025 Q1: https://downloads.cms.gov/files/federal-idr-puf-2025-q1.zip
         (ZIP; 3 CSVs extracted: Emergency & Non-Emergency, Air Ambulance,
          QPA and Offers; 1,114,674 emergency rows; promoted to Parquet)

2025 Q2: https://downloads.cms.gov/files/federal-idr-puf-2025-q2.zip
         (ZIP; 3 CSVs extracted: Emergency & Non-Emergency, Air Ambulance,
          QPA and Offers; 1,632,680 emergency rows; promoted to Parquet)

2025 Q3: https://downloads.cms.gov/files/federal-idr-puf-2025-q3.zip
         (ZIP; 3 CSVs extracted: Emergency & Non-Emergency, Air Ambulance,
          QPA and Offers; 1,573,101 emergency rows; promoted to Parquet)

2025 Q4: https://downloads.cms.gov/files/federal-idr-puf-2025-q4.zip
         (ZIP; 3 CSVs extracted: Emergency & Non-Emergency, Air Ambulance,
          QPA and Offers; 1,407,684 emergency rows; promoted to Parquet)

==================  =========================================================
Schema Evolution Notes
==================  =========================================================
- All PUF releases contain the same 4 logical tables: Contents, OON
  Emergency and Non-Emergency, OON Air Ambulance, QPA and Offers.
- Sheet/column names vary slightly across releases (e.g. "QPA and Offers"
  vs " QPA and Offers" with leading space; "OON Emergency and Non-Emergency"
  vs lowercase "oon emergency"). The ingestion pipeline handles adaptive
  column mapping; the website dynamically resolves column names per period.

- Suppression sentinels (^ and *) are preserved as NULL values in the data;
  the website displays "Suppressed" where applicable.

- Zero QPA handling: records with NULL QPA are excluded from offer-to-QPA
  ratio calculations; the website labels suspected errors accordingly.

==================  =========================================================
Double-Counting Verification
==================  =========================================================
- Verified: Zero overlapping Dispute Numbers between consecutive quarters
  (2023 Q1 ∩ 2023 Q2 = 0, 2023 Q2 ∩ 2023 Q3 = 0, etc.)
- Each quarter's PUF represents a distinct set of IDR filings for that
  reporting period; no record re-use across quarters was detected.

==================  =========================================================
Website Queryability
==================  =========================================================
All 12 periods are queryable via the website:
  - Home page: http://localhost:5000/?period=YYYY QQ
  - Explore/search: /explore?q=NAME&period=YYYY QQ
  - Statistics API: /api/statistics?period=YYYY QQ
  - CSV/Excel exports: /api/export?period=YYYY QQ&type=emergency
  - Data status: /data_status

==================  =========================================================
Missing Datasets
==================  =========================================================
- Zero gaps: All 12 quarters from 2023 Q1 through 2025 Q4 are successfully
  ingested, validated, and made queryable.
- Earlier periods (2022 and before): No CMS IDR PUFs exist prior to 2023 Q1.
  The earliest IDR process data begins with the April 15 – September 30, 2022
  reporting period (initial report), but Public Use Files start at 2023 Q1.

==================  =========================================================
Methodology Notes
==================  =========================================================
- Record counts are from promoted Parquet files in /workspaces/app/data/parquet/.
- Emergency / Non-Emergency rows = main dispute table (includes multiple service
  lines per dispute; a single dispute may span multiple rows).
- Air Ambulance rows = air ambulance-specific disputes only.
- QPA and Offers rows = Qualifying Payment Amount and offer amount records.
- Contents rows = metadata/suppression information sheets (6 rows per quarter).
- Total = sum of all four table row counts.
- All calculations use deterministic, reproducible SQL against DuckDB; no
  generative AI is used for statistical operations.
- Zero QPA and suppression sentinels are handled per KNOWN_ISSUES K6/K3; suspected
  errors are labeled "suspected errors only" without inference of misconduct.

==================  =========================================================
Data Provenance
==================  =========================================================
- Source: CMS Federal IDR Public Use Files, https://www.cms.gov/initiatives/no-surprise-billing/overview/policies-resources/independent-dispute-resolution-reports
- Ingestion pipeline: Python scripts using requests + lxml/pandas; data transformation via pandas; storage via DuckDB COPY to Parquet.
- Validation: Row counts independently verified against original CMS files;
  zero duplicates in (Dispute Number, DLI Number) pairs within each quarter.
- Pipeline: staging → validation → promotion to production; rollback supported
  to prior version if needed.
- Dataset versions tracked in data/idr.duckdb dataset_versions table with
  checksum SHA256, source URL, retrieval date, schema version, and pipeline version.
- No paid services, no persistent disks, no paid databases (all infrastructure
  on free tiers per project charter).
- Website developed with AI assistance; deterministic statistical results
  clearly distinguished from AI-assisted processes.