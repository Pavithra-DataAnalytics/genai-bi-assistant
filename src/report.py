from datetime import date


def build_report(history):
    """Turn the chat history into one Markdown report."""
    lines = [
        "# Superstore Analytics Report",
        f"Generated on {date.today().isoformat()}",
        "",
        "Data: Superstore sample sales, 2014 to 2017. "
        "Policies mentioned are fictional samples written for a learning project.",
        "AI-generated answers can be wrong. Check the SQL and sources before relying on them.",
        "",
    ]

    for i, r in enumerate(history, start=1):
        lines.append(f"## {i}. {r['question']}")
        lines.append(f"Route used: {r['route']}")
        lines.append("")

        if r["answer"]:
            lines.append(r["answer"])
            lines.append("")

        if r["sql"]:
            lines.append("SQL used:")
            lines.append("```sql")
            lines.append(r["sql"])
            lines.append("```")
            lines.append("")

        if r["table"] is not None and not r["table"].empty:
            lines.append("Result:")
            lines.append("```")
            lines.append(r["table"].head(20).to_string(index=False))
            lines.append("```")
            lines.append("")

        if r["sources"]:
            lines.append("Sources: " + ", ".join(name for name, _ in r["sources"]))
            lines.append("")

    return "\n".join(lines)