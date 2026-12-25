import json
import os
import traceback

from flask import Flask, Response, jsonify, render_template, request

from agents import build_search_agent, build_reader_agent, writer_chain, critic_chain
from pipeline import invoke_with_retry

app = Flask(__name__)


def as_text(content):
    """Gemini kabhi string deta hai, kabhi list of blocks."""
    if isinstance(content, str):
        return content
    return "".join(
        b if isinstance(b, str) else b.get("text", "") for b in content
    )


def ask(agent, prompt, name):
    result = invoke_with_retry(
        agent, {"messages": [{"role": "user", "content": prompt}]}, name
    )
    return as_text(result["messages"][-1].content)


def line(data):
    return json.dumps(data) + "\n"


def run(topic):
    try:
        yield line({"step": 0})
        search = ask(
            build_search_agent(),
            f"Search the web for detailed research on {topic}. "
            "Include recent developments and source URLs.",
            "Search Agent",
        )

        yield line({"step": 1})
        research = ask(
            build_reader_agent(),
            f"Topic: {topic}\n\nSearch results:\n{search}\n\n"
            "Read the relevant URLs with scrape_url and return a detailed, "
            "structured summary. Keep source URLs.",
            "Reader Agent",
        )

        yield line({"step": 2})
        report = invoke_with_retry(
            writer_chain, {"topic": topic, "research": research}, "Research Writer"
        )

        yield line({"step": 3})
        critique = invoke_with_retry(
            critic_chain, {"report": report}, "Research Critic"
        )

        yield line({"result": {
            "topic": topic,
            "report": report,
            "critique": critique,
            "research": research,
        }})
    except Exception:
        traceback.print_exc()
        yield line({"error": "Research failed"})


@app.get("/")
def home():
    return render_template("index.html")


@app.post("/api/research")
def research_api():
    data = request.get_json(silent=True) or {}
    topic = str(data.get("topic", "")).strip()
    if not topic or len(topic) > 300:
        return jsonify(error="Topic must be 1 to 300 characters"), 400
    return Response(
        run(topic),
        mimetype="application/x-ndjson",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


if __name__ == "__main__":
    app.run(port=5000)