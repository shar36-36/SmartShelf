import pandas as pd
from mlxtend.frequent_patterns import apriori, association_rules
from mlxtend.preprocessing import TransactionEncoder


def analyze_baskets(conn):
    rows = conn.execute("""
        SELECT t.bill_id, p.name
        FROM transaction_items t
        JOIN products p ON t.product_id = p.id
        JOIN transactions b ON t.bill_id = b.bill_id
    """).fetchall()

    baskets = {}

    for bill_id, product_name in rows:
        baskets.setdefault(bill_id, set()).add(product_name)

    transactions = [sorted(items) for items in baskets.values()]

    result = {
        "transaction_count": len(transactions),
        "frequent_itemsets": [],
        "rules": []
    }

    if not transactions:
        return result

    encoder = TransactionEncoder()
    encoded = encoder.fit(transactions).transform(transactions)

    basket_df = pd.DataFrame(
        encoded,
        columns=encoder.columns_
    )

    frequent = apriori(
        basket_df,
        min_support=0.30,
        use_colnames=True
    )

    frequent = frequent.sort_values(
        "support", ascending=False
    )

    for _, row in frequent.iterrows():
        if len(row["itemsets"]) >= 2:
            result["frequent_itemsets"].append({
                "products": sorted(row["itemsets"]),
                "support": float(row["support"])
            })

    if not result["frequent_itemsets"]:
        return result

    rules = association_rules(
        frequent,
        metric="confidence",
        min_threshold=0.60
    )

    rules = rules.sort_values(
        ["lift", "confidence", "support"],
        ascending=False
    )

    for _, row in rules.head(10).iterrows():
        result["rules"].append({
            "antecedent": sorted(row["antecedents"]),
            "consequent": sorted(row["consequents"]),
            "support": float(row["support"]),
            "confidence": float(row["confidence"]),
            "lift": float(row["lift"])
        })

    return result
