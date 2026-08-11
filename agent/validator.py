FORBIDDEN_KEYWORDS = ["DROP", "DELETE", "UPDATE", "INSERT", "ALTER", "TRUNCATE"]
ALLOWED_TABLE = "transactions"

def validate_sql(sql_query: str) -> tuple[bool, str]:
    """
    Checks a SQL query before execution.
    Returns (is_valid, reason)
    """
    query_upper = sql_query.upper()

    # check for destructive keywords
    for word in FORBIDDEN_KEYWORDS:
        if word in query_upper:
            return False, f"Query rejected: contains forbidden keyword '{word}'"

    # check it only touches the known table
    if ALLOWED_TABLE not in sql_query.lower():
        return False, f"Query rejected: does not reference the allowed table '{ALLOWED_TABLE}'"

    return True, "Query passed validation"