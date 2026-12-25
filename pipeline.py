
import time
import traceback

from agents import (
    build_search_agent,
    build_reader_agent,
    writer_chain,
    critic_chain
)


# ==========================================
# RETRY FUNCTION
# ==========================================

def invoke_with_retry(agent, payload, agent_name, max_retries=3):

    for attempt in range(1, max_retries + 1):

        try:
            print(f"\n{agent_name}: Attempt {attempt}/{max_retries}")

            result = agent.invoke(payload)

            return result

        except Exception as e:

            print(f"\n{agent_name} Error: {e}")

            if attempt < max_retries:

                wait_time = attempt * 5

                print(f"Retrying in {wait_time} seconds...")
                time.sleep(wait_time)

            else:

                raise RuntimeError(
                    f"{agent_name} failed after {max_retries} attempts."
                ) from e


# ==========================================
# MAIN RESEARCH PIPELINE
# ==========================================

def run_research_agents(topic: str) -> dict:

    state = {}

    # ======================================
    # 1. SEARCH AGENT
    # ======================================

    print("\n" + "=" * 50)
    print("SEARCH AGENT WORKING")
    print("=" * 50)

    search_agent = build_search_agent()

    search_result = invoke_with_retry(
        search_agent,
        {
            "messages": [
                {
                    "role": "user",
                    "content": (
                        f"Search the web for detailed research on {topic}. "
                        "Find relevant facts, articles, recent developments "
                        "and source URLs. Return a detailed research summary."
                    )
                }
            ]
        },
        "Search Agent"
    )

    state["search_result"] = search_result["messages"][-1].content

    print("\nSEARCH COMPLETED!")
    print("\nSearch Result:\n")
    print(state["search_result"])


    # ======================================
    # 2. READER AGENT
    # ======================================

    print("\n" + "=" * 50)
    print("READER AGENT WORKING")
    print("=" * 50)

    reader_agent = build_reader_agent()

    reader_result = invoke_with_retry(
        reader_agent,
        {
            "messages": [
                {
                    "role": "user",
                    "content": f"""
                    Analyze the research collected by the Search Agent.

                    Research Topic:
                    {topic}

                    Search Results:
                    {state["search_result"]}

                    Your Tasks:

                    1. Read the search results carefully.
                    2. Identify the relevant source URLs.
                    3. Use scrape_url to read relevant web pages.
                    4. Extract important facts and findings.
                    5. Identify recent developments.
                    6. Remove irrelevant and repetitive information.
                    7. Preserve source URLs.
                    8. Do not invent facts.
                    9. Return a detailed, structured research summary.

                    Make sure you return the final research analysis.
                    """
                }
            ]
        },
        "Reader Agent"
    )

    state["research"] = reader_result["messages"][-1].content

    print("\nREADER COMPLETED!")
    print("\nResearch Summary:\n")
    print(state["research"])


    # ======================================
    # 3. RESEARCH WRITER
    # ======================================

    print("\n" + "=" * 50)
    print("RESEARCH WRITER WORKING")
    print("=" * 50)

    writer_result = invoke_with_retry(
        writer_chain,
        {
            "topic": topic,
            "research": state["research"]
        },
        "Research Writer"
    )

    state["report"] = writer_result

    print("\nWRITER COMPLETED!")
    print("\nFINAL RESEARCH REPORT:\n")
    print(state["report"])


    # ======================================
    # 4. RESEARCH CRITIC
    # ======================================

    print("\n" + "=" * 50)
    print("RESEARCH CRITIC WORKING")
    print("=" * 50)

    critic_result = invoke_with_retry(
        critic_chain,
        {
            "report": state["report"]
        },
        "Research Critic"
    )

    state["critique"] = critic_result

    print("\nCRITIC COMPLETED!")
    print("\nCRITIC REVIEW:\n")
    print(state["critique"])


    # ======================================
    # PIPELINE COMPLETED
    # ======================================

    print("\n" + "=" * 50)
    print("ALL AGENTS COMPLETED SUCCESSFULLY!")
    print("=" * 50)

    return state


# ==========================================
# MAIN EXECUTION
# ==========================================

if __name__ == "__main__":

    topic = input("\nEnter a research topic: ").strip()

    if not topic:
        print("Error: Research topic cannot be empty.")
    else:

        try:

            result = run_research_agents(topic)

        except Exception as e:

            print("\nPIPELINE FAILED!")
            print(f"\nError: {e}")

            traceback.print_exc()
