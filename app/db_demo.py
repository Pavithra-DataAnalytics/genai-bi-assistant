import sqlite3
import pandas as pd
import streamlit as st

st.title("Profit by region")

conn = sqlite3.connect("file:database/superstore.db?mode=ro", uri=True)
df = pd.read_sql(
    """
    SELECT region, ROUND(SUM(profit), 2) AS total_profit
    FROM orders
    GROUP BY region
    ORDER BY total_profit DESC
    """,
    conn,
)
conn.close()

st.dataframe(df)
st.bar_chart(df.set_index("region"))