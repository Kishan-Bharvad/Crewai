import os
from crewai import LLM, Agent, Task, Crew, Process
from crewai.tools import tool
from dotenv import load_dotenv
from neo4j import GraphDatabase
import google.generativeai as genai
from docx import Document
from docx.shared import Inches

# Load environment variables
load_dotenv()

# Initialize LLM
llm = LLM(
    model="gemini/gemini-2.5-flash",
    provider="google",
    temperature=0.7,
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

# Function to save report as .docx
def save_to_docx(task_output):
    doc = Document()
    doc.add_heading('Hospital Financial Report', 0)
    
    # Header
    doc.add_heading('Invoice', level=1)
    doc.add_paragraph('Company Name: XYZ Hospital')
    doc.add_paragraph('Invoice Date: August 13, 2025')
    doc.add_paragraph('Invoice Number: INV-001')
    
    # Customer Details (Assuming patient ID 9 data)
    doc.add_heading('Customer Details', level=2)
    doc.add_paragraph('Name: John Doe')  # Replace with actual patient data from Neo4j
    doc.add_paragraph('Address: 123 Main St, City, Country')
    doc.add_paragraph('Contact: john.doe@example.com')
    
    # Table
    table = doc.add_table(rows=6, cols=4)
    table.style = 'Table Grid'
    headers = ['Item Description', 'Quantity', 'Unit Price', 'Total']
    for i, header in enumerate(headers):
        table.rows[0].cells[i].text = header
    
    # Use task output (Neo4j query results) or fallback to sample data
    result = task_output if task_output else ""
    sample_data = []
    
    if result and "Neo4j query failed" not in result:
        # Parse Neo4j results (assuming format: description, quantity, unit_price, total)
        for row in result.split("\n"):
            try:
                # Assuming result is a string like "<Record description='Consultation' quantity=2 unit_price=100 total=200>"
                # Adjust parsing based on actual Neo4j output format
                parts = row.replace("<Record ", "").replace(">", "").split()
                desc = parts[0].split("=")[1].strip("'")
                qty = int(parts[1].split("=")[1])
                unit_price = float(parts[2].split("=")[1])
                total = float(parts[3].split("=")[1])
                sample_data.append((desc, qty, unit_price, total))
            except Exception as e:
                print(f"Error parsing Neo4j result: {e}")
                sample_data.append(('Error', 0, 0, 0))
    else:
        # Fallback sample data
        sample_data = [
            ('Consultation', 2, 100, 200),
            ('Lab Tests', 1, 150, 150),
            ('Medication', 3, 50, 150),
            ('X-Ray', 1, 200, 200),
            ('Follow-up Visit', 1, 80, 80),
        ]
    
    for row_idx, (desc, qty, unit_price, total) in enumerate(sample_data, 1):
        table.rows[row_idx].cells[0].text = desc
        table.rows[row_idx].cells[1].text = str(qty)
        table.rows[row_idx].cells[2].text = f"${float(unit_price):.2f}"
        table.rows[row_idx].cells[3].text = f"${float(total):.2f}"
    
    # Summary Section
    doc.add_heading('Summary', level=2)
    subtotal = sum(float(row[3]) for row in sample_data)
    doc.add_paragraph(f'Subtotal: ${subtotal:.2f}')
    doc.add_paragraph('Tax (10%): $78.00')
    doc.add_paragraph('Discounts: $0.00')
    doc.add_paragraph(f'Grand Total: ${subtotal + 78:.2f}')
    
    # Footer
    doc.add_heading('Footer', level=2)
    doc.add_paragraph('Notes: Payment due within 30 days.')
    doc.add_paragraph('Contact: billing@xyzhospital.com')
    
    doc.save('report1.docx')
    print("Report saved to report1.docx")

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

# Tasks
search_task = Task(
    description="""
    1. Fetch all data from the Neo4j graph database.
    2. Validate the consistency of node properties and relationships (e.g., missing fields, orphan nodes).
    3. Describe how the data is structured and how various entities are related.
    """,
    expected_output="Generate report summarizing structure, relationships, and data quality of the graph.",
    agent=search_data_agent,
    tools=[query_neo4j_tool],
    llm=llm
)

report_task = Task(
    description="""
    Generate a Hospital's financial report styled like a Power BI invoice template using transactional data for patient ID 9.
    Use the Neo4j query tool to fetch bill information with the following Cypher query:
    MATCH (p:Patient {patient_id: 9})-[:HAS_VISIT]->(v:Visit)-[:HAS_TREATMENT]->(t:Treatment)
    RETURN t.description, t.quantity, t.unit_price, t.quantity * t.unit_price AS total
    """,
    expected_output="""
    A structured financial report in invoice format, including:
    - Header: Company name, logo (placeholder), invoice date, invoice number.
    - Customer Details: Name, address, contact information.
    - Table:
        * Columns: Item Description, Quantity, Unit Price, Total
        * At least 5 rows of data from Neo4j or sample data if query fails
    - Summary Section:
        * Subtotal, Tax (%), Discounts, Grand Total
    - Footer: Notes, payment terms, and contact info for queries.
    - Save as a .docx file.
    """,
    agent=report_generator,
    tools=[query_neo4j_tool],
    llm=llm,
    output_file="report1.docx",
    callback=save_to_docx
)

# Crew
crew = Crew(
    agents=[search_data_agent, report_generator],
    tasks=[search_task, report_task],
    process=Process.sequential
)

# Run the crew
result = crew.kickoff(inputs={'topic': 'GIVE ME THE PATIENT ID 9 BILL INFORMATION'})
print(result)
