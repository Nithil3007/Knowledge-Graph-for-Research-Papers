# Q&A Agent for Research Papers

A question-and-answer agent that allows users to identify links across research papers and provides answers to paper-specific queries.
The project is designed to take a collection of research papers in PDF format and transform them into a structured knowledge graph. This graph can then be queried through a chatbot interface to answer questions about the papers, find connections between them, and retrieve specific information.

## Steps

1.  **PDF to JSON**: The first step is to process the PDF files and extract structured information from them. This is done using the 'src/data_processing/pdf_parser.py' script, which uses the OpenAI API to parse the PDFs and convert them into a structured JSON format.

2.  **JSON to Knowledge Graph**: The JSON files are then used to build a knowledge graph in Neo4j. The 'src/graph/builder.py' script contains the Cypher statements to create nodes for research papers, authors, sections, keywords, and more, and to establish the relationships between them.

3.  **Defining Data Retrieval Functions**: The 'src/graph/service.py' file contains the 'PaperSearchService' class, which defines a set of functions for querying the knowledge graph. These functions use Cypher queries to retrieve information about papers, authors, key points, and the connections between papers.

4.  **Creating the App**: The user-facing application is a Streamlit chatbot defined in 'src/agent/app.py'. This application uses the 'semantic-kernel' library to create an AI agent that can understand user questions and use the functions in the 'PaperSearchService' to find answers in the knowledge graph. The 'src/agent/plugin.py' file defines the 'PaperPlugin', which exposes the data retrieval functions to the semantic kernel.

## Run

1.  **Set up the Environment**:
    *   Create a virtual environment: 'python3 -m venv venv'
    *   Activate the virtual environment: 'source venv/bin/activate'
    *   Install the required packages: 'pip install -r requirements.txt'

2.  **Configure Environment Variables**:
    *   Create a '.env' file in the root directory.
    *   Add your OpenAI API key and Neo4j credentials to the '.env' file:
        '''
        OPENAI_API_KEY="your-openai-api-key"
        NEO4J_URI="bolt://localhost:7687"
        NEO4J_USER="neo4j"
        NEO4J_PASSWORD="your-neo4j-password"
        '''

3.  **Process the Data**:
    *   Place your research papers (in PDF format) in the 'data/input' directory.
    *   Run the PDF parsing script: 'python -m src.data_processing.pdf_parser'
    *   Run the graph building script: 'python -m src.graph.builder'

4.  **Run the Application**:
    *   Start the Streamlit application: 'streamlit run src/agent/app.py'

