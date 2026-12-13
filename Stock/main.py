from crewai import Crew,Process
from task import get_price_update_task,analyze_price_trend_task
from agent import stock_price_new, stock_researcher

crew = Crew(
    agents=[stock_researcher,stock_price_new],
    tasks=[analyze_price_trend_task,get_price_update_task],
    process=Process.sequential,
)

result=crew.kickoff(inputs={'topic':'Aggies Logistic Ltd.'})
print(result)