
import os
from crewai import LLM, Agent, Task, Crew, Process
from crewai_tools import FileReadTool
from dotenv import load_dotenv
from crewai.tools import tool
import pdfplumber
from neo4j import GraphDatabase
load_dotenv()

llm = LLM(
    model="gemini/gemini-2.5-flash",  
    provider="google",  
    temperature=0.3,
    api_key=os.getenv("GEMINI_API_KEY")
)

# Neo4j Query Function (standalone for direct use if needed)
def run_neo4j_query(query: str) -> str:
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

# Neo4j Tool for CrewAI
@tool("Neo4j Knowledge Tool")
def query_neo4j_tool(query: str) -> str:
    """Runs a Cypher query on the local Neo4j DB and returns the result as a string."""
    return run_neo4j_query(query)

@tool("PDF Reader Tool")
def read_pdf_tool(file_path: str) -> str:
    """Reads a PDF file and returns its text content as a string."""
    try:
        with pdfplumber.open(file_path) as pdf:
            text = "\n".join(page.extract_text() or "" for page in pdf.pages)
        return text
    except Exception as e:
        return f"Failed to read PDF: {e}"

pdf_to_html_agent = Agent(
    role="PDF to HTML Converter",
    goal="Read a PDF file and recreate it as HTML/CSS while keeping the design and colors.",
    backstory=(
        "You are a skilled web designer who can take the text and visual structure of a PDF "
        "and reproduce it exactly in HTML and CSS."
    ),
    tools=[read_pdf_tool],
    verbose=True,
    llm=llm
)

# Agents
search_data_agent = Agent(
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

search_task = Task(
  description="""
  1. Fetch all data from the Neo4j graph database.
  2. Validate the consistency of node properties and relationships (e.g., missing fields, orphan nodes).
  3. Describe how the data is structured and how various entities are related.
  """,
  expected_output=" Generate report summarizing structure, relationships, and data quality of the graph.",
  agent=search_data_agent,
  tools=[query_neo4j_tool],
  llm=llm
)
# 4️⃣ Task to read and convert
pdf_to_html_task = Task(
    description="""
    Use the PDF Reader Tool with the provided {file_path} from inputs to read the PDF.   
    Then, recreate the exact structure, colors, and layout as HTML5 with inline CSS.  

    Requirements:
    - Keep the text, headings, and tables as they appear.
    - Match colors, fonts, and spacing.
    - Include placeholders for images or logos from the PDF.
    - Return only the HTML code, no explanations.
    """,
    expected_output="A single valid HTML document string styled like the PDF.",
    agent=pdf_to_html_agent,
    tools=[read_pdf_tool],
    llm=llm
)

# 5️⃣ Crew setup
crew = Crew(
    agents=[pdf_to_html_agent],
    tasks=[pdf_to_html_task],
    process=Process.sequential
)

pdf_path = "C:\\Users\\Kishan\\Desktop\\Crewai\\medical-hospital-invoice-template.pdf"  # Path to your PDF file
result_html = crew.kickoff(inputs={"file_path": pdf_path})
print(result_html)  # HTML string output
