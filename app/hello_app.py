import streamlit as st

st.set_page_config(page_title="Superstore Assistant", page_icon="📊")
st.title("Superstore Analytics Assistant")
st.caption("Step 1: a chat shell that only repeats your question")

if "messages" not in st.session_state:
    st.session_state.messages = []

for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.write(m["content"])

question = st.chat_input("Ask a question about the sales data")

if question:
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.write(question)

    reply = f"You asked: {question}"
    st.session_state.messages.append({"role": "assistant", "content": reply})
    with st.chat_message("assistant"):
        st.write(reply)