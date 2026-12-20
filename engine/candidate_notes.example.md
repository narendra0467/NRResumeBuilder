# Candidate notes (example)

Copy this file to `candidate_notes.md` and fill it in with your real details. Claude Code reads it before every build. `candidate_notes.md` is gitignored so your private notes never get pushed.

Everything below is for the fictional sample candidate, Jordan Rivera.

## Snapshot

- Title I apply as: Senior Data Engineer
- Years of experience: 7+
- Work authorization: U.S. citizen, no sponsorship needed
- Open to: remote, or hybrid in Denver
- Target salary: $150K-$175K base

## Roles (most recent first, company line exactly as it should print)

| Company line | Dates | Notes |
|---|---|---|
| Brightline Retail Co. - Senior Data Engineer | Mar 2022 - Present, Remote | Databricks lakehouse, Kafka, data quality, CI/CD |
| Harbor Health Analytics - Data Engineer | Jun 2019 - Feb 2022, Denver, CO | Claims and eligibility, Airflow, HIPAA, Tableau |
| Summit Logistics - Data Analyst | Jul 2017 - May 2019, Denver, CO | SQL, SSIS, Python report automation |

## Approved metrics (the only numbers Claude may use)

| Theme | Real metric |
|---|---|
| Performance | daily load 3 hrs to 40 min; no missed deadlines in 8 months |
| Cost | 35% lower monthly compute after lakehouse migration; ~$4K/month EMR savings |
| Scale | 5M+ Kafka events/day; 8 source systems; 60+ pipelines with DQ checks |
| Healthcare | 6 payer feeds; 2M+ members; 15 HIPAA-compliant dashboards |
| Efficiency | ~50% fewer ad-hoc requests; 10+ hrs/week of manual reporting removed |

## Tools I can claim

- Daily: Python, SQL, PySpark, Databricks, Delta Lake, Kafka, Airflow, Terraform, GitHub Actions, Tableau
- Used on real projects: Snowflake, dbt, AWS (S3, Glue, EMR), Azure Data Factory, Great Expectations, SSIS, SQL Server
- Adjacent (soft-fill only): Power BI, Looker, GCP BigQuery

## Do not claim

- Kubernetes, Flink, Informatica, any security clearance
- Team management (I have mentored, never managed)

## Stories for screening questions

- **Pipeline reliability:** the 7am sales load. Found full-table reads and a skewed join, moved to incremental reads and a broadcast join, 3 hrs to 40 min, no misses since.
- **Data quality:** an upstream feed started sending duplicate orders. Added duplicate and freshness checks to every pipeline, so bad loads now fail before dashboards refresh.
- **Stakeholders:** finance kept asking for one-off extracts. Built documented, curated tables and a short guide, and ad-hoc requests roughly halved.

## Voice

- Short sentences. Plain words. Numbers over adjectives.
- First person, no hype, no "passionate".
