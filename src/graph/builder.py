from neo4j import GraphDatabase
import json
import os
from dotenv import load_dotenv
import openai
import httpx

load_dotenv()

CREATE_GRAPH_STATEMENT = """
WITH $data AS data

// Create ResearchPaper node
MERGE (rp:ResearchPaper {title: data.title})
ON CREATE SET
  rp.overall_summary = data.overall_summary,
  rp.objective = data.objective,
  rp.method = data.method,
  rp.conclusion = data.conclusion,
  rp.limitations = data.limitations,
  rp.future_work = data.future_work,
  rp.paper_id = $paper_id

// Create and connect authors
FOREACH (author_name IN data.authors |
  MERGE (a:Author {name: author_name})
  MERGE (a)-[:AUTHORED]->(rp)
)

// Create affiliations
FOREACH (affiliation_name IN data.affiliations |
  MERGE (aff:Affiliation {name: affiliation_name})
)

// Connect authors to affiliations
WITH rp, data
UNWIND data.authors AS author_name
MATCH (a:Author {name: author_name})
WHERE (a)-[:AUTHORED]->(rp)
UNWIND data.affiliations AS affiliation_name
MATCH (aff:Affiliation {name: affiliation_name})
MERGE (a)-[:AFFILIATED_WITH]->(aff)

// Create and connect keywords
FOREACH (keyword IN data.keywords |
  MERGE (k:Keyword {name: keyword})
  MERGE (rp)-[:HAS_KEYWORD]->(k)
)

// Create and connect sections
FOREACH (section IN data.sections |
  CREATE (s:Section {
    title: section.section_title,
    summary: section.section_summary
  })
  MERGE (rp)-[:HAS_SECTION]->(s)
  FOREACH (key_point IN section.key_points |
    MERGE (kp:KeyPoint {text: key_point})
    MERGE (s)-[:CONTAINS_KEY_POINT]->(kp)
  )
)

// Create and connect datasets
FOREACH (dataset IN data.datasets |
  MERGE (d:Dataset {name: dataset})
  MERGE (rp)-[:USES_DATASET]->(d)
)

// Create and connect metrics
FOREACH (metric IN data.metrics |
  MERGE (m:Metric {name: metric})
  MERGE (rp)-[:USES_METRIC]->(m)
)

// Create and connect results
FOREACH (result IN data.results |
  MERGE (r:Result {description: result})
  MERGE (rp)-[:HAS_RESULT]->(r)
)
"""

CREATE_VECTOR_INDEX_STATEMENT = """
CREATE VECTOR INDEX section_summary_embedding IF NOT EXISTS
    FOR (s:Section) ON (s.embedding)
    OPTIONS {indexConfig: {`vector.dimensions`: 1536, `vector.similarity_function`:'cosine'}}
"""

CREATE_FULL_TEXT_INDICES = [
    ("researchPaperTitleIndex", "CREATE FULLTEXT INDEX researchPaperTitleIndex IF NOT EXISTS FOR (rp:ResearchPaper) ON EACH [rp.title]"),
    ("authorNameIndex", "CREATE FULLTEXT INDEX authorNameIndex IF NOT EXISTS FOR (a:Author) ON EACH [a.name]"),
    ("keywordNameIndex", "CREATE FULLTEXT INDEX keywordNameIndex IF NOT EXISTS FOR (k:Keyword) ON EACH [k.name]"),
    ("sectionTitleIndex", "CREATE FULLTEXT INDEX sectionTitleIndex IF NOT EXISTS FOR (s:Section) ON EACH [s.title]"),
    ("sectionSummaryIndex", "CREATE FULLTEXT INDEX sectionSummaryIndex IF NOT EXISTS FOR (s:Section) ON EACH [s.summary]")
]


EMBEDDINGS_STATEMENT = """
MATCH (s:Section {title: $section_title})
WHERE s.summary IS NOT NULL
SET s.embedding = $embedding
"""

def index_exists(driver, index_name):
    check_index_query = "SHOW INDEXES WHERE name = $index_name"
    result = driver.execute_query(check_index_query, index_name=index_name)
    return len(result.records) > 0

def create_full_text_indices(driver):
    for index_name, create_query in CREATE_FULL_TEXT_INDICES:
        if not index_exists(driver, index_name):
            print(f"Creating index: {index_name}")
            driver.execute_query(create_query)
        else:
            print(f"Index {index_name} already exists.")

def get_embedding(client, text, model="text-embedding-3-small"):
   text = text.replace("\n", " ")
   return client.embeddings.create(input = [text], model=model).data[0].embedding

def main():
    NEO4J_URI = os.getenv('NEO4J_URI')
    NEO4J_USER = os.getenv('NEO4J_USERNAME')
    NEO4J_PASSWORD = os.getenv('NEO4J_PASSWORD')
    OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')

    if not NEO4J_PASSWORD:
        print("Error: NEO4J_PASSWORD environment variable not set.")
        print("Please create a .env file and add NEO4J_PASSWORD='your_password'")
        exit(1)
    
    if not OPENAI_API_KEY:
        print("Error: OPENAI_API_KEY environment variable not set.")
        print("Please create a .env file and add OPENAI_API_KEY='your_key'")
        exit(1)

    # httpx client that will be used by the openai client
    http_client = httpx.Client()
    client = openai.OpenAI(api_key=OPENAI_API_KEY, http_client=http_client)
    JSON_PAPER_FOLDER = './data/output/'

    driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))

    json_papers = [filename for filename in os.listdir(JSON_PAPER_FOLDER) if filename.endswith('.json')]
    paper_id = 1
    for json_paper in json_papers:
        with open(os.path.join(JSON_PAPER_FOLDER, json_paper), 'r') as file:
            json_data = json.load(file)
            print(f"Processing {json_paper}...")
            driver.execute_query(CREATE_GRAPH_STATEMENT, data=json_data, paper_id=paper_id)
            
            print(f"Generating embeddings for {json_paper}...")
            for section in json_data.get("sections", []):
                if section.get("section_summary"):
                    embedding = get_embedding(client, section["section_summary"])
                    driver.execute_query(
                        EMBEDDINGS_STATEMENT, 
                        section_title=section["section_title"], 
                        embedding=embedding
                    )
            paper_id += 1

    print("Creating full-text indices...")
    create_full_text_indices(driver)

    print("Creating vector index...")
    driver.execute_query(CREATE_VECTOR_INDEX_STATEMENT)

    driver.close()
    print("Graph creation and indexing complete.")

if __name__ == "__main__":
    main()
