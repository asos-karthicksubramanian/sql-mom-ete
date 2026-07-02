# AUTOMIC Job Inventory Report
**Generated:** 2026-07-02  
**Database:** ETE_AUTOMIC  
**Connection:** etepreunormsd01:1531/ETEMOM

---

## Executive Summary

| Metric | Count |
|--------|-------|
| **Total Jobs** | 2,761 |
| **Active Jobs** | 2,454 |
| **Inactive Jobs** | 307 |
| **Job Types** | JOBS, JOBF (File Transfer), JOBG (Job Group) |

---

## Job Type Breakdown

| Type | Description | Count |
|------|-------------|-------|
| JOBS | Standard Jobs | 2,714 |
| JOBF | File Transfer Jobs | 45 |
| JOBG | Job Groups | 2 |

---

## Key Statistics

- **Inactivity Rate:** 11.1% (307 inactive out of 2,761)
- **Active Job Rate:** 88.9% (2,454 active)

---

## Export Data

To get the **complete list of all 2,761 jobs with names and status**, run this query in SQLcl:

```sql
SELECT 
    OH_NAME as JOB_NAME,
    OH_OTYPE as JOB_TYPE,
    CASE WHEN OH_INACTIVE = 1 THEN 'INACTIVE' ELSE 'ACTIVE' END as STATUS,
    OH_CRDATE as CREATED_DATE
FROM OH
WHERE OH_OTYPE IN ('JOBS', 'JOBF', 'JOBG')
AND OH_DELETEFLAG = 0
ORDER BY OH_NAME;
```

---

## Finding Specific Jobs

### Query by Status:
```sql
-- Find all INACTIVE jobs
SELECT OH_NAME, OH_OTYPE FROM OH 
WHERE OH_INACTIVE = 1 AND OH_DELETEFLAG = 0 ORDER BY OH_NAME;

-- Find all ACTIVE jobs
SELECT OH_NAME, OH_OTYPE FROM OH 
WHERE OH_INACTIVE = 0 AND OH_DELETEFLAG = 0 ORDER BY OH_NAME;
```

### Query by Name Pattern:
```sql
-- Find all jobs containing 'PRICE'
SELECT OH_NAME, OH_OTYPE, 
       CASE WHEN OH_INACTIVE = 1 THEN 'INACTIVE' ELSE 'ACTIVE' END as STATUS
FROM OH 
WHERE UPPER(OH_NAME) LIKE '%PRICE%' AND OH_DELETEFLAG = 0 ORDER BY OH_NAME;
```

### Query by Job Type:
```sql
-- Find all File Transfer jobs
SELECT OH_NAME FROM OH WHERE OH_OTYPE = 'JOBF' AND OH_DELETEFLAG = 0 ORDER BY OH_NAME;

-- Find all Job Groups
SELECT OH_NAME FROM OH WHERE OH_OTYPE = 'JOBG' AND OH_DELETEFLAG = 0 ORDER BY OH_NAME;
```

---

## Recent Jobs (Created in Last 90 Days)

```sql
SELECT OH_NAME, OH_OTYPE, OH_CRDATE,
       CASE WHEN OH_INACTIVE = 1 THEN 'INACTIVE' ELSE 'ACTIVE' END as STATUS
FROM OH 
WHERE OH_DELETEFLAG = 0 
AND OH_CRDATE >= TRUNC(SYSDATE - 90)
ORDER BY OH_CRDATE DESC;
```

---

## Common Job Prefixes/Categories

Based on naming conventions in your Automic environment:

| Prefix | Purpose | Example |
|--------|---------|---------|
| ALLOC.* | Allocation Management | ALLOC.ALC_DAILY_CLEANUP |
| BATCH.* | Batch Processing | BATCH.CALL_XMATTERS_* |
| RMS.* | Retail Management System | RMS.INVAPRG, RMS.NB_GENERIC_PURGE |
| RD.* | Reporting/Data | RD.NB_ITEM_STATUS_PROD_DTL_REFRESH |
| RPM.* | Retail Planning/Merchandising | RPM.FUTURE_RETAIL_ROLLUP |
| RPAS.* | RPAS Integration | RPAS.SDW_NB_* |
| SP.* | SP Module | SP.SC_EMAIL_ORDER_PURGE |
| INT_* | Integration Jobs | INT_ACTUALINTAKE_LOADMEASURES |

---

## Next Steps

To analyze these jobs for cost optimization (based on your MOM methodology):

1. **Get Execution Frequency:** Query AH (Activity History) table
2. **Identify Consolidation Candidates:** Jobs running >100 times/day
3. **Analyze Peak Hours:** Look for scheduling optimization opportunities
4. **Group Similar Jobs:** Consolidate by category prefix

Would you like help generating detailed queries for any of these analyses?
