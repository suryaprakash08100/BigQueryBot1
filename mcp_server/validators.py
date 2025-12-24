from config.config_loader import SETTINGS

def validate_sql(sql: str):
    sql_lower = sql.lower()

    # 1️⃣ Allow only SELECT
    if not sql_lower.strip().startswith("select"):
        raise ValueError("Only SELECT queries are allowed")

    # 2️⃣ Block unsafe keywords
    for keyword in SETTINGS["bigquery"]["blocked_keywords"]:
        if keyword.lower() in sql_lower:
            raise ValueError(f"Blocked SQL keyword: {keyword}")

    # 3️⃣ Enforce dataset allow-list
    allowed_datasets = SETTINGS["bigquery"]["allowed_datasets"]
    if not any(ds in sql_lower for ds in allowed_datasets):
        raise ValueError("Query references an unauthorized dataset")

    return True
