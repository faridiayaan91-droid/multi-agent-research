
import os
from dotenv import load_dotenv

from langchain.agents import create_agent
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from tools import web_search, scrape_url


# ==============================
# LOAD ENVIRONMENT
# ==============================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ENV_PATH = os.path.join(BASE_DIR, ".env")

load_dotenv(dotenv_path=ENV_PATH, override=True)

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError(
        f"GEMINI_API_KEY not found in .env file: {ENV_PATH}"
    )


# ==============================
# GEMINI LLM
# ==============================

llm = ChatGoogleGenerativeAI(
    model ="gemini-3.5-flash-lite",
    temperature=0,
    api_key=api_key
)


# ==============================
# 1. SEARCH AGENT
# ==============================

def build_search_agent():

    return create_agent(
        model=llm,
        tools=[web_search],
        system_prompt="""
        You are an expert web research search agent.

        Your task is to search the internet for the given research topic.

        Instructions:
        1. Use web_search tool to find relevant information.
        2. Search for recent and reliable information.
        3. Collect useful facts and relevant URLs.
        4. Avoid irrelevant information.
        5. Return the research findings clearly.
        6. Do not invent facts or sources.

        Always provide a meaningful final response.
        """
    )


# ==============================
# 2. READER AGENT
# ==============================

def build_reader_agent():

    return create_agent(
        model=llm,
        tools=[scrape_url],
        system_prompt="""
        You are an expert research analyst and reader.

        You receive research gathered by the Search Agent.

        Your responsibilities:

        1. Read the provided research carefully.
        2. Identify the most important findings.
        3. Extract useful facts and explanations.
        4. Identify relevant URLs from the research.
        5. Use scrape_url tool to read relevant web pages.
        6. Compare information when multiple sources are available.
        7. Remove repetitive and irrelevant information.
        8. Prepare a detailed research summary.
        9. Return the summary in clear structured language.

        Do not invent facts.
        Do not return an empty response.
        If scraping fails, use the provided search results.
        """
    )


# ==============================
# 3. RESEARCH WRITER
# ==============================

write_prompt = ChatPromptTemplate.from_messages([

    (
        "system",
        """
        You are an expert professional research writer.

        Write clear, structured, insightful and detailed reports.

        Use only the research provided.
        Do not invent facts, statistics or sources.
        Maintain a professional writing style.
        """
    ),

    (
        "human",
        """
        Write a detailed research report on the topic below.

        Topic:
        {topic}

        Research gathered:
        {research}

        Structure the report as:

        1. Introduction

        2. Key Findings
           - Explain at least 3 important findings.
           - Provide detailed explanations.
           - Include relevant examples when supported.

        3. Current Developments
           - Explain the latest developments found in the research.

        4. Impact and Future Scope

        5. Conclusion

        6. Sources
           - List all URLs found during research.

        Write a detailed, accurate and professional report.
        """
    )

])

writer_chain = write_prompt | llm | StrOutputParser()


# ==============================
# 4. RESEARCH CRITIC
# ==============================

critic_prompt = ChatPromptTemplate.from_messages([

    (
        "system",
        """
        You are a strict and constructive research report critic.

        Evaluate the report for:
        - Accuracy
        - Research quality
        - Depth of analysis
        - Structure
        - Clarity
        - Source quality
        - Completeness

        Be honest and specific.
        """
    ),

    (
        "human",
        """
        Review the research report below.

        Report:
        {report}

        Respond in this exact format:

        Score: x/10

        Strengths:
        - ...
        - ...

        Areas to Improve:
        - ...
        - ...

        Missing Information:
        - ...

        One-line Verdict:
        - ...

        Give honest and actionable feedback.
        """
    )

])

critic_chain = critic_prompt | llm | StrOutputParser()
