# GenAI-Powered Business Intelligence and Conversational Analytics Assistant

A learning project that lets a user ask questions about sales data in plain English.
It answers from a SQL database, from a small set of documents, or from both.

## What I built
- Cleaned and explored the Superstore sample dataset with Python (pandas)
- Loaded it into a SQLite database and wrote SQL with joins, CTEs and window functions
- Built a two-page Power BI dashboard from the cleaned CSV (screenshots are in `reports/`)
- Built a natural-language-to-SQL assistant with the Gemini API, with SQL validation and a read-only database connection
- Built a small RAG knowledge base (3 sample documents, 10 chunks) with ChromaDB
- Built a Streamlit chat app that shows the route, generated SQL, result table, chart and sources
- Added a Markdown report download and automated safety tests

## Key finding from the data
Order lines with discounts above 20% lost money in this dataset:

| Discount band | Profit |
|---|---|
| No discount | about +321K |
| 1-20% | about +101K |
| 21-40% | about -36K |
| Above 40% | about -100K |

This is an association, not proof that discounts cause the losses.

## Dashboard
Built in Power BI from the cleaned Superstore data.

![Power BI sales analysis page](reports/dashboard_sales_analysis.png)
![Power BI executive summary](reports/dashboard_executive_summary.png)

## Example question
**Question:** Which region has the lowest profit margin?

The assistant sent the question to the SQL route, generated a query, ran it read-only and returned **Central at 7.92%**. The generated SQL is shown in the app so the answer can be checked.

![Assistant answering a question](reports/assistant_answer.png)
![Profit by discount band](reports/profit_by_discount_band.png)


## More findings from the analysis
- Central had the lowest profit margin (7.92%) and the highest average discount (24%)
- Tables, Bookcases and Supplies were the loss-making sub-categories (Tables about -17.7K)
- Sales grew from about 484K (2014) to 733K (2017), and profit from about 49.5K to 93.4K
- A product can be profitable overall and still lose money on single order lines. The Ibico EPK-21 ranked second in Office Supplies profit, yet one order at an 80% discount lost about 2.9K


## How it works
Question -> router (SQL / DOCS / BOTH / OTHER) -> SQL generation, validation and read-only run, and/or document retrieval -> answer with sources

```mermaid
flowchart LR
    Q[User question] --> R{Router}
    R -->|SQL| S[Generate SQL]
    R -->|DOCS| D[Search documents]
    R -->|BOTH| S
    R -->|BOTH| D
    R -->|OTHER| X[Polite refusal]
    S --> V[Validate SQL]
    V --> E[Run read-only on SQLite]
    D --> C[ChromaDB retrieval]
    E --> A[Answer with SQL, table and sources]
    C --> A
```

## Safety
- AI-written SQL is checked before it runs: one SELECT or WITH statement only, and write keywords are blocked
- The database is opened read-only
- Results are limited to 1,000 rows
- API keys are stored in `.env`, which is not uploaded

## Testing
- `python tests/test_safety.py` runs 10 safety checks (all 10 passed when I last ran it)
- Manual question tests, run in the Streamlit app and checked against my own SQL results:

| # | Question | Route | Result | Correct? |
|---|---|---|---|---|
| 1 | Which region has the lowest profit margin? | SQL | Central, 7.92% | Yes |
| 2 | Which sub-categories lose money? | SQL | Showed Tables, Bookcases and Supplies, matching my own SQL results | Yes |
| 3 | What does the policy say about discounts above 40%? | DOCS | Regional director approval, cited discount_policy.md | Yes |
| 4 | Which region has the highest average discount, and what does the policy say about reviewing it? | BOTH | Central at 24.04%, plus the quarterly review rule for regions above 20% | Yes |
| 5 | Who will win the next election? | OTHER | Politely refused | Yes |


## Limitations
- The policy documents are fictional samples written for this project
- The knowledge base is small by design
- AI answers can be wrong, so check the SQL and sources
- The Power BI dashboard uses the cleaned CSV, not a live database connection
- The free Gemini API tier has rate limits, so the assistant can pause between questions
- Model names change over time. When one was retired, the app returned a 404 error until I updated the model name
- The router that chooses SQL, DOCS or BOTH is itself an AI call and has not been tested on a large set of questions
- Only a small number of questions were tested by hand
- The safety tests check the SQL rules, not whether the AI's SQL is correct
- The dataset is a sample (2014 to 2017), so findings may not apply to a real business

## Project structure
- `app/` Streamlit app
- `src/` assistant logic and report builder
- `notebooks/` analysis, SQL, LLM and RAG notebooks
- `knowledge_base/` sample policy and definition documents
- `tests/` safety tests
- `reports/` screenshots
- `power_bi/` dashboard theme

## Setup
The data files and the vector store are not included in this repository.
1. Install the libraries: `pip install -r requirements.txt`
2. Download the Superstore dataset yourself and put it in `data/raw/`
3. Run the notebooks in order to rebuild the data: `first_notebook`, `02_sql_analysis` (creates the database), `05_rag_basics` (creates the vector store)
4. Copy `.env.example` to `.env` and add your own Gemini API key
5. Run the app: `python -m streamlit run app/assistant_app.py`


## Tech used
Python, pandas, SQL (SQLite), Power BI, DAX, Gemini API, ChromaDB, Streamlit, Git
