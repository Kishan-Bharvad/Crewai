from crewai import Agent,LLM
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
import os
from tools import serper_tool
load_dotenv()

# llm= ChatGoogleGenerativeAI(model="gemini-2.0-flash",
#                             temperature=0.2,
#                             max_output_tokens=1024,
#                             google_api_key=os.getenv("GEMINI_API_KEY")
#                             # provider="gemini"
#                         )

llm = LLM(
    model="gemini/gemini-2.0-flash",  # or "gemini/gemini-2.0-flash"
    temperature=0.7
)

# Main agent: Performs in-depth research on the topic
stock_researcher = Agent(
    role="Senior Researcher",
    goal="Uncover the latest updates on whether the price of {topic} is going high or low.",
    verbose=True,
    memory=True,
    backstory=(
        "You are a market-savvy financial analyst with a strong background in stock market trends, "
        "macroeconomic indicators, and sector analysis. Your job is to constantly monitor relevant news, "
        "financial reports, and sentiment analysis to inform whether a stock or commodity is trending upward or downward."
    ),
    tools=[serper_tool],  # You could plug in a web scraping tool, news API, financial data retriever, etc.
    llm=llm,
    allow_delegation=True
)

# Helper agent: Focuses on real-time stock price data extraction
stock_price_new = Agent(
    role="Real-Time Market Tracker",
    goal="Extract and report the latest price movements of {topic}, indicating if the trend is upward or downward.",
    verbose=True,
    memory=True,
    backstory=(
        "You are an expert in financial data APIs and real-time market dashboards. "
        "Your focus is to provide accurate, up-to-the-minute price changes for stocks, indices, or commodities. "
        "You support the research team with actionable, real-time insights that help in forming broader analysis."
    ),
    tools=[serper_tool],  # You can plug in APIs like Yahoo Finance, Alpha Vantage, etc.
    llm=llm,
    allow_delegation=False  # Keeps this agent focused on execution, not orchestration
)