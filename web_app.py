import os
import time

from flask import Flask, request, render_template_string
from search_engine import SearchEngine

app = Flask(__name__)

engine = SearchEngine(
    os.path.join("partial_indexes", "final_index.jsonl"),
    os.path.join("partial_indexes", "doc_id_to_url.json"),
    os.path.join("partial_indexes", "alphabet_index.json")
)

HTML = """
<html>
<body>
    <h1>Search Engine</h1>

    <form method="GET">
        <input type="text" name="q" value="{{ query }}" placeholder="Enter query">
        <button type="submit">Search</button>
    </form>

    {% if query %}
        <h2>Top 5 results for "{{ query }}" ({{ time_spent }} ms)</h2>
        {% if results %}
            <ol>
            {% for url, score in results %}
                <li>
                    <a href="{{ url }}" target="_blank">{{ url }}</a>
                    <br>Score: {{ "%.4f"|format(score) }}
                </li>
            {% endfor %}
            </ol>
        {% else %}
            <p>No results found.</p>
        {% endif %}
    {% endif %}
</body>
</html>
"""

@app.route("/")
def home():
    query = request.args.get("q", "").strip()
    results = []
    time_spent = 0

    if query:
        start_time = time.perf_counter()
        results = engine.search_with_scores(query, top_k=5)
        time_spent = int((time.perf_counter() - start_time) * 1000)

    return render_template_string(HTML, query=query, results=results, time_spent=time_spent)

if __name__ == "__main__":
    app.run(debug=True)
