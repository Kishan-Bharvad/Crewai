import os
from crewai import LLM
from crewai.tools import tool
from dotenv import load_dotenv
from neo4j import GraphDatabase
import google.generativeai as genai
from crewai import Agent, Task, Crew, Process 
llm = LLM(
        model="gemini/gemini-2.5-flash",  
        provider="google",             
        temperature=0.7,
        api_key=os.getenv("GEMINI_API_KEY")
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
from docx import Document
from datetime import date

def create_invoice(data):
    doc = Document()

    # Header
    doc.add_heading('HOSPITAL INVOICE', level=0)
    doc.add_paragraph(f"Invoice Date: {date.today()} | Invoice #: {data['bill_id']}")

    # Personal Info Table
    table = doc.add_table(rows=6, cols=2)
    table.style = 'Table Grid'
    table.cell(0,0).text, table.cell(0,1).text = "Patient ID", data['patient_id']
    table.cell(1,0).text, table.cell(1,1).text = "Name", data['full_name']
    table.cell(2,0).text, table.cell(2,1).text = "Birth Date", str(data['birth_date'])
    table.cell(3,0).text, table.cell(3,1).text = "Gender", data['gender']
    table.cell(4,0).text, table.cell(4,1).text = "Provider Name", data['provider_name']
    table.cell(5,0).text, table.cell(5,1).text = "Bill ID", data['bill_id']

    # Expense Table
    doc.add_heading('Expenses', level=1)
    exp_table = doc.add_table(rows=1, cols=2)
    exp_table.style = 'Table Grid'
    hdr_cells = exp_table.rows[0].cells
    hdr_cells[0].text = 'Description'
    hdr_cells[1].text = 'Price'

    total = 0
    for field in ['FoodExpense', 'EDVisitCharge', 'RoomExpense', 'ICUExpense', 'DrugExpense', 'DiagnosisExpense']:
        row_cells = exp_table.add_row().cells
        row_cells[0].text = field
        price = float(data[field])
        row_cells[1].text = f"${price:,.2f}"
        total += price

    # Grand Total
    doc.add_paragraph(f"Grand Total: ${total:,.2f}")

    # Footer
    doc.add_paragraph("Thank you for your payment. Please contact us for any billing inquiries.")

    doc.save("hospital_invoice.docx")


report_generator = Agent(
    role="Medical Invoice Query Specialist",
    goal="Understand the Neo4j hospital billing database structure and generate accurate Cypher queries to retrieve patient billing details for invoice creation.",
    backstory=(
        "You are an expert in hospital billing systems, skilled at reading database schemas "
        "and writing Cypher queries to extract exactly the data needed for structured invoices. "
        "You ensure the queries are correct, efficient, and return all necessary details."
    ),
    verbose=True,
    tools=[query_neo4j_tool],  # Your custom Neo4j query execution tool
    llm=llm
)
report_task = Task(
    description="""
    1. Read the database schema and understand available nodes/relationships for patient billing.
      - user input {topic} this is a patient id generate invoice based on this given patient id
    2. Generate a Cypher query to retrieve:
       - Patient ID, Bill ID, Name, Birth Date, Gender, Provider Name
       - Expenses: FoodExpense, EDVisitCharge, RoomExpense, ICUExpense, DrugExpense, DiagnosisExpense
    3. Return data in a structured format to be transformed into a `.docx` invoice.
    4. Format the invoice with:
       - Header: Hospital name, logo placeholder, invoice date, invoice number
       - Personal Information section
       - Itemized table for expenses with price
       - Grand Total calculation
       - Footer with notes and payment terms
    """,
    expected_output="""
    A `.docx` hospital invoice file with:
    - Header section
    - Personal info table
    - Itemized expenses table (Description | Price)
    - Grand Total
    - Footer
    """,
    agent=report_generator,
    tools=[query_neo4j_tool],
    llm=llm,
    output_file="hospital_invoice.docx"
)
# Crew
crew = Crew(
  agents=[report_generator],
  tasks=[report_task],
  process=Process.sequential
)
result = crew.kickoff(inputs={'topic': 'patirnt id : 9'})
