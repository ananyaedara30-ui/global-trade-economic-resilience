# MongoDB Atlas Live Demonstration Queries (`AnanyaCluster`)

**Database:** `ananya_big_data_trade` · **Collection:** `world_bank_wdi_raw` (1,085 documents · 217 economies · 2020–2024)  
Use these copy-paste queries in **MongoDB Atlas → Browse Collections → Data Explorer (Filter / Aggregation)** or **MongoDB Compass / PyMongo** during your live academic presentation or viva!

---

## Part A — Quick Data Explorer Filter Queries (Paste into Atlas "Filter" Box)

### 1. Inspect One Major Economy Across All 5 Years (Germany)
```json
{ "country_iso3": "DEU" }
```
*Sort:* `{ "year": 1 }` — shows Germany's exact 2020–2024 GDP, GDP per capita, population, internet %, and urbanization %.

### 2. Prove Missing Values Were Preserved (Not Silently Imputed)
```json
{ "internet_users_pct": null, "year": 2024 }
```
*Talking point:* Shows countries where 2024 ITU internet reporting lagged — preserved transparently as `null` rather than invented.

### 3. Find Economies Missing GDP in 2024
```json
{ "gdp_current_usd": null, "year": 2024 }
```

### 4. High-Digital, High-Income Economies in 2024 (`GDP/capita >= $40,000` & `Internet >= 90%`)
```json
{
  "year": 2024,
  "gdp_per_capita_usd": { "$gte": 40000 },
  "internet_users_pct": { "$gte": 90 }
}
```
*Sort:* `{ "gdp_per_capita_usd": -1 }`

### 5. Prove `S19` (Taiwan) Is Absent from World Bank WDI (Explaining Our `LEFT JOIN` Decision!)
```json
{ "country_iso3": "S19" }
```
*Result:* `0 documents` — live proof of why an `INNER JOIN` would silently drop **\$2.47 trillion** of Taiwan merchandise exports from CEPII BACI!

---

## Part B — Aggregation Pipelines (Paste into Atlas "Aggregation" Tab)

### 6. Count Documents & Null Rates per Year (Data Quality Audit Inside MongoDB)
```json
[
  {
    "$group": {
      "_id": "$year",
      "economies": { "$sum": 1 },
      "missing_gdp": {
        "$sum": { "$cond": [{ "$eq": ["$gdp_current_usd", null] }, 1, 0] }
      },
      "missing_internet": {
        "$sum": { "$cond": [{ "$eq": ["$internet_users_pct", null] }, 1, 0] }
      },
      "total_gdp_trillion_usd": {
        "$sum": { "$divide": [{ "$ifNull": ["$gdp_current_usd", 0] }, 1000000000000] }
      }
    }
  },
  { "$sort": { "_id": 1 } }
]
```

### 7. Top 10 Largest Economies by 2024 GDP
```json
[
  { "$match": { "year": 2024, "gdp_current_usd": { "$ne": null } } },
  { "$sort": { "gdp_current_usd": -1 } },
  { "$limit": 10 },
  {
    "$project": {
      "_id": 0,
      "country_iso3": 1,
      "country_name": 1,
      "gdp_trillion_usd": { "$round": [{ "$divide": ["$gdp_current_usd", 1000000000000] }, 2] },
      "internet_users_pct": { "$round": ["$internet_users_pct", 1] }
    }
  }
]
```

### 8. Fastest Digital-Adoption Improvers (2020 → 2024 Internet Penetration Gain)
```json
[
  { "$match": { "year": { "$in": [2020, 2024] }, "internet_users_pct": { "$ne": null } } },
  { "$sort": { "year": 1 } },
  {
    "$group": {
      "_id": "$country_iso3",
      "country_name": { "$first": "$country_name" },
      "net_2020": { "$first": "$internet_users_pct" },
      "net_2024": { "$last": "$internet_users_pct" },
      "years_present": { "$sum": 1 }
    }
  },
  { "$match": { "years_present": 2 } },
  { "$addFields": { "gain_pct_pts": { "$round": [{ "$subtract": ["$net_2024", "$net_2020"] }, 1] } } },
  { "$sort": { "gain_pct_pts": -1 } },
  { "$limit": 10 }
]
```

---

## Part C — Live Index Verification in PyMongo (Show Index Usage via `explain()`)

```python
import certifi
from pymongo import MongoClient
from src.utils.config import load_config

cfg = load_config()
client = MongoClient(cfg.mongodb_uri, tlsCAFile=certifi.where())
coll = client[cfg.mongodb_db_name][cfg.mongodb_wdi_collection]

# 1. Inspect unique compound index
print(coll.index_information())

# 2. Prove an ISO-3 + year query uses IXSCAN (index scan), not COLLSCAN!
plan = coll.find({"country_iso3": "DEU", "year": 2024}).explain()
print("Winning stage:", plan["queryPlanner"]["winningPlan"])
client.close()
```
