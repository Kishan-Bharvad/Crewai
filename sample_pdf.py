import os
import shutil
from crewai import LLM, Agent, Task, Crew, Process
from crewai_tools import FileReadTool, tool  # Import tool from crewai_tools
from neo4j import GraphDatabase
import pdfkit
from datetime import datetime
from dotenv import load_dotenv

# Suppress Pydantic warnings if needed (optional)
import warnings
warnings.filterwarnings("ignore", category=DeprecationWarning)

# Load environment variables
load_dotenv()

# Initialize LLM
llm = LLM(
    model="gemini/gemini-2.5-flash",
    provider="google",
    temperature=0.7,
    api_key=os.getenv("GEMINI_API_KEY")
)

# Custom Neo4j Tool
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

# File reading tool
file_tool = FileReadTool(file_path="Hospital-format.pdf")

# Report Generator Agent
report_generator = Agent(
    role="Medical Invoice Query Specialist",
    goal="Generate accurate Cypher queries to retrieve patient billing details and structure them for invoice creation.",
    backstory=(
        "You are an expert in hospital billing systems, skilled at reading database schemas "
        "and writing Cypher queries to extract data for structured invoices. "
        "You ensure queries are efficient and return all necessary details."
    ),
    verbose=True,
    tools=[query_neo4j_tool],
    llm=llm
)

# PDF Formatter Agent
pdf_agent = Agent(
    role="PDF Formatter",
    goal="Convert extracted information into a structured HTML/CSS report matching the provided PDF template's style and layout.",
    backstory=(
        "You are an expert document formatter who ensures generated content matches "
        "the provided PDF template’s fonts, headings, spacing, and section arrangement."
    ),
    tools=[file_tool],
    llm=llm
)

# Task to Generate Billing Data
report_task = Task(
    description="""
    1. Understand the Neo4j hospital billing database schema for patient billing.
    2. For the provided patient ID {topic}, generate a Cypher query to retrieve:
       - Patient ID, Bill ID, Name, Birth Date, Gender, Provider Name
       - Expenses: FoodExpense, EDVisitCharge, RoomExpense, ICUExpense, DrugExpense, DiagnosisExpense
    3. Structure the data as JSON for further processing.
    """,
    expected_output="A JSON object containing patient billing details.",
    agent=report_generator,
    tools=[query_neo4j_tool],
    llm=llm
)

# Task to Format Invoice as HTML
format_task = Task(
    description="""
    1. Read the provided PDF template (Hospital-format.pdf) using the file tool to study its structure (headings, tables, fonts, alignment, order).
    2. Using the billing data from the previous task, create an HTML string with embedded CSS to match the template's layout, including:
       - Header: Hospital name, logo placeholder, invoice date, invoice number
       - Personal Information: Patient ID, Name, Birth Date, Gender, Provider Name
       - Itemized Table: Description, Price for each expense (Food, ED Visit, Room, ICU, Drug, Diagnosis)
       - Grand Total: Sum of all expenses
       - Footer: Notes and payment terms
    3. Ensure the HTML/CSS is valid and styled to match the template’s appearance.
    """,
    expected_output="A valid HTML string with embedded CSS styled to match the Hospital-format.pdf template.",
    agent=pdf_agent,
    tools=[file_tool],
    llm=llm,
    output_file="invoice.html"
)

# Crew Definition
crew = Crew(
    agents=[report_generator, pdf_agent],
    tasks=[report_task, format_task],
    process=Process.sequential
)

# Execute Crew
try:
    result = crew.kickoff(inputs={'topic': 'patient id: 9'})
except Exception as e:
    print(f"CrewAI execution failed: {e}")
    exit(1)

# Generate PDF from HTML
try:
    # Define wkhtmltopdf path
    path_wkhtmltopdf = shutil.which("wkhtmltopdf")
    if not path_wkhtmltopdf:
        raise RuntimeError("wkhtmltopdf is not installed or not available on PATH")
    config = pdfkit.configuration(wkhtmltopdf=path_wkhtmltopdf)

    # Ensure result is a string (HTML)
    if not isinstance(result, str):
        result = str(result)

    # Write HTML to file for debugging
    with open("invoice.html", "w", encoding="utf-8") as f:
        f.write(result)

    # Convert HTML to PDF
    output_path = os.path.join(os.path.dirname(__file__), "output.pdf")
    pdfkit.from_string(result, output_path, configuration=config)
    print(f"PDF generated successfully at: {output_path}")

except Exception as e:
    print(f"PDF generation failed: {e}")
    import traceback
    traceback.print_exc()
