import os
from crewai import LLM
from crewai.tools import tool
from dotenv import load_dotenv
from neo4j import GraphDatabase
import google.generativeai as genai
from crewai import Agent, Task, Crew, Process

llm = LLM(
        model="gemini/gemini-2.0-flash",  
        provider="google",             
        temperature=0.7,
        api_key=os.getenv("GOOGLE_API_KEY")
    )

@tool("Neo4j Knowledge Tool")
def query_neo4j_tool(query: str) -> str:
    """Runs a Cypher query on the local Neo4j DB and returns the result as a string."""
    uri = "bolt://localhost:7687"
    user = "neo4j"
    password = os.getenv("NEO4J_PASSWORD")

    driver = GraphDatabase.driver(uri, auth=(user, password))
    
    try:
        with driver.session() as session:
            result = session.run(query)
            return "\n".join(str(record) for record in result)
    except Exception as e:
        return f"Neo4j query failed: {e}"
    finally:
        driver.close()


serarch_data_agent = Agent(
    role="Medical Data Analyst",
    goal="Fetch, validate, and understand the structure of patient medical records from Neo4j",
    backstory=(
        "You are a skilled medical data analyst with expertise in graph databases. "
        "Your job is to extract all relevant data, validate its integrity, understand relationships between entities "
        "like patients, visits, diagnoses, and treatments, and summarize the dataset's structure."
    ),
  verbose=True,
  tools=[query_neo4j_tool],
  llm=llm
)
report_generator = Agent(
    role="Medical Insights Specialist",
    goal="Answer specific questions from validated Neo4j graph data by filtering out data using cypher queries",
    backstory=(
        "You are a domain expert who uses validated patient data to generate accurate, concise responses "
        "to medical queries such as total costs, patient history, admissions, or treatment plans."
    ), 
    verbose=True,
    tools=[query_neo4j_tool],
    llm=llm
  )

search_task = Task(
  description="""
  1. Fetch all data from the Neo4j graph database.
  2. Validate the consistency of node properties and relationships (e.g., missing fields, orphan nodes).
  3. Describe how the data is structured and how various entities are related.
  """,
  expected_output="A 2-paragraph report summarizing structure, relationships, and data quality of the graph.",
  agent=serarch_data_agent,
  tools=[query_neo4j_tool],
  llm=llm
)


# print(f"\n report task : {search_task}")

report_task = Task(
  description="""
    Based on the validated Neo4j graph data, generate a detailed 3-paragraph report that answers the following user query:{topic}
    
    Start by analyzing the structure of the question, identify relevant nodes and relationships in the database, 
    then query the data and write a clear, medically accurate summary.
    """,
  expected_output="A detailed 2-paragraph report answering the user query.",
  agent=report_generator,
  tools=[query_neo4j_tool],
  llm=llm,
  output_file="report.txt",
)
# print(f"\n report task : {report_task}")

# Crew
crew = Crew(
  agents=[serarch_data_agent,report_generator],
  tasks=[search_task,report_task],
  process=Process.sequential
)

result = crew.kickoff(inputs={'topic': 'give me the Patient id 9 every details with generate whole bill'})
