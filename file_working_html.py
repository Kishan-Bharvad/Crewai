
import os
import pdfplumber
from crewai import LLM, Agent, Task, Crew, Process
from crewai.tools import tool
from dotenv import load_dotenv
from neo4j import GraphDatabase

# ------------------- CONFIG -------------------
load_dotenv()

PDF_PATH = os.path.join(os.path.dirname(__file__), "medical-hospital-invoice-template.pdf")
NEO4J_URI = "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD")

# LLM Config
llm = LLM(
    model="gemini/gemini-2.5-flash",
    provider="google",
    temperature=0.3,
    api_key=os.getenv("GEMINI_API_KEY")
)

# ------------------- TOOLS -------------------
@tool("PDF Layout Reader Tool")
def read_pdf_layout_tool(file_path: str) -> str:
    """Reads PDF and extracts layout info without text."""
    try:
        if not os.path.exists(file_path):
            return f"Error: File not found at '{file_path}'"
        if not file_path.lower().endswith(".pdf"):
            return "Error: Must be a PDF."

        layout_info = []
        with pdfplumber.open(file_path) as pdf:
            for page_num, page in enumerate(pdf.pages, start=1):
                shapes = page.objects.get("rect", []) + page.objects.get("line", [])
                fills = page.objects.get("fill", [])
                images = page.images
                layout_info.append({
                    "page_number": page_num,
                    "shapes_count": len(shapes),
                    "fills_count": len(fills),
                    "images_count": len(images),
                    "width": page.width,
                    "height": page.height
                })

        return str(layout_info)
    except Exception as e:
        return f"Failed to read PDF: {e}"

@tool("Neo4j Query Executor Tool")
def query_neo4j_tool(query: str) -> str:
    """Executes Cypher query and returns results as JSON string."""
    try:
        driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
        with driver.session() as session:
            result = session.run(query)
            records = [record.data() for record in result]
        driver.close()
        return str(records)
    except Exception as e:
        return f"Neo4j query failed: {e}"

# ------------------- AGENTS -------------------
pdf_to_html_agent = Agent(
    role="PDF Design Extractor",
    goal="Convert PDF design to HTML/CSS with placeholders instead of text.",
    backstory="You recreate the style of a PDF exactly but replace all text with placeholders.",
    tools=[read_pdf_layout_tool],
    verbose=True,
    llm=llm
)

report_generator = Agent(
    role="Medical Invoice Query Specialist",
    goal="Fetch patient billing details from Neo4j in structured JSON.",
    backstory="You are skilled in querying hospital billing databases for invoices.",
    tools=[query_neo4j_tool],
    verbose=True,
    llm=llm
)

html_data_merger = Agent(
    role="HTML Data Inserter",
    goal="Merge HTML template with patient billing data.",
    backstory="You insert structured data into an existing HTML layout while preserving formatting.",
    tools=[],
    verbose=True,
    llm=llm
)

# ------------------- TASKS -------------------
pdf_to_html_task = Task(
    description=f"""
    Use the PDF Layout Reader Tool with: {PDF_PATH}
    - Recreate PDF as HTML5 + inline CSS
    - Replace all text with PLACEHOLDER_1, PLACEHOLDER_2, etc.
    - Keep shapes, colors, spacing, and images as placeholders
    - Output only HTML code
    """,
    expected_output="HTML template string with placeholders",
    agent=pdf_to_html_agent
)

report_task = Task(
    description="""
    Query Neo4j for patient_id = 9.
    Return:
    - Patient ID, Name, Admit Date, Birth Date, Gender
    - All expense categories with prices
    Output JSON.
    """,
    expected_output="Structured JSON of patient details and expenses",
    agent=report_generator
)

merge_task = Task(
    description="""
    Take HTML template from Task 1 and JSON from Task 2.
    Replace placeholders in HTML with matching JSON data fields.
    Ensure formatting matches original layout.
    Output final HTML document.
    """,
    expected_output="Final HTML with patient details filled in",
    agent=html_data_merger
)

# ------------------- CREW -------------------
crew = Crew(
    agents=[pdf_to_html_agent, report_generator, html_data_merger],
    tasks=[pdf_to_html_task, report_task, merge_task],
    process=Process.sequential
)

# ------------------- RUN -------------------
if __name__ == "__main__":
    print("Generating invoice...")
    final_result = crew.kickoff(inputs={})
    print(final_result)
