import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.append(str(Path(__file__).resolve().parent.parent))
from src.assistant import answer_question
from src.report import build_report

st.set_page_config(page_title="Superstore Assistant", page_icon="📊", layout="wide")
st.title("Superstore Analytics Assistant")
st.caption("Data: Superstore sample sales (2014 to 2017). The policies are fictional samples. "
           "AI answers can be wrong, so check the SQL and sources.")

if "history" not in st.session_state:
    st.session_state.history = []

with st.sidebar:
    st.header("Try these questions")
    st.markdown(
        "- Which region has the lowest profit margin?\n"
        "- Which sub-categories lose money?\n"
        "- Show total sales and profit for each year\n"
        "- What does the policy say about discounts above 40%?\n"
        "- Which region has the highest average discount, and what does our policy say about reviewing it?"
    )
    if st.button("Clear chat"):
        st.session_state.history = []
        st.rerun()

    if st.session_state.history:
        st.download_button(
            "Download report (Markdown)",
            build_report(st.session_state.history),
            file_name="superstore_report.md",
            mime="text/markdown",
        )


def show(r):
    st.caption(f"Route: {r['route']}")
    if r["answer"]:
        st.write(r["answer"])
    if r["sql"]:
        with st.expander("Generated SQL"):
            st.code(r["sql"], language="sql")
    table = r["table"]
    if table is not None:
        st.dataframe(table, use_container_width=True)
        # draw a chart only for a simple "label + number" table
        if (len(table.columns) == 2 and 1 < len(table) <= 30
                and pd.api.types.is_numeric_dtype(table.iloc[:, 1])
                and not pd.api.types.is_numeric_dtype(table.iloc[:, 0])):
            st.bar_chart(table.set_index(table.columns[0]))
        st.download_button("Download result as CSV", table.to_csv(index=False),
                           file_name="result.csv", mime="text/csv",
                           key=f"dl_{id(r)}")
    if r["sources"]:
        with st.expander("Sources used"):
            for name, distance in r["sources"]:
                st.write(f"- {name} (distance {distance})")


for r in st.session_state.history:
    with st.chat_message("user"):
        st.write(r["question"])
    with st.chat_message("assistant"):
        show(r)

question = st.chat_input("Ask a question about the sales data")

if question:
    with st.chat_message("user"):
        st.write(question)
    with st.chat_message("assistant"):
        try:
            with st.spinner("Thinking..."):
                result = answer_question(question)
        except Exception as e:
            result = {"question": question, "route": "ERROR", "sql": None, "table": None,
                      "answer": f"Something went wrong: {str(e)[:200]}", "sources": []}
        show(result)
    st.session_state.history.append(result)
    st.rerun()