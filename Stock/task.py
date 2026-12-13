from crewai import Task
from agent import stock_price_new, stock_researcher

# Task for stock_price_new agent - real-time data
get_price_update_task = Task(
    description=(
        "Get the most recent and accurate market data for {topic}. "
        "Your goal is to extract the current price, previous day's price, and any directional trend "
        "(e.g., price is going up or down). Be precise and factual. Avoid speculation."
    ),
    expected_output=(
        "Return the current price, percentage change, and indicate whether the price is going upward, downward, or stable."
    ),
    agent=stock_price_new,
    async_execution=False,
    output_file="price_update.txt"  # Optional: Save output for chaining
)

# Task for stock_researcher agent - analysis
analyze_price_trend_task = Task(
    description=(
        "Analyze whether the price of {topic} is expected to go higher or lower based on current data, "
        "news headlines, and macroeconomic indicators. Use the output from the real-time price tracking agent, "
        "but also expand using your financial expertise and reasoning."
    ),
    expected_output=(
        "Provide a comprehensive summary on the trend direction of {topic}. Include reasoning based on news, "
        "market sentiment, technical or macroeconomic data. Conclude whether the trend is up, down, or uncertain."
    ),
    agent=stock_researcher,
    async_execution=False,
    depends_on=[get_price_update_task],
    output_file="trend_analysis.txt"  # Optional: Save final insight
)
