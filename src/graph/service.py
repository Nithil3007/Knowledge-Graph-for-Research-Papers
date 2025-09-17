from neo4j import GraphDatabase
from typing import List, Optional

class PaperSearchService:
    def __init__(self, uri, user, pwd):
        self._driver = GraphDatabase.driver(uri, auth=(user, pwd))

    def get_paper_properties(self, paper_title: str) -> dict:
        """Retrieve the relevant properties of a given paper name."""
        query = """
        MATCH (rp:ResearchPaper {title: $paper_title})
        RETURN rp.title AS title, 
               rp.overall_summary AS summary, 
               rp.objective AS objective, 
               rp.method AS method, 
               rp.conclusion AS conclusion
        """
        records, _, _ = self._driver.execute_query(query, paper_title=paper_title)
        return records[0].data() if records else None

    def get_key_points(self, paper_title: str, section_title: Optional[str] = None) -> List[dict]:
        """Retrieve the key points from a given paper, optionally filtered by section."""
        if section_title:
            query = """
            MATCH (rp:ResearchPaper {title: $paper_title})-[:HAS_SECTION]->(s:Section {title: $section_title})-[:CONTAINS_KEY_POINT]->(kp:KeyPoint)
            RETURN s.title AS section, collect(kp.text) AS key_points
            """
            records, _, _ = self._driver.execute_query(query, paper_title=paper_title, section_title=section_title)
        else:
            query = """
            MATCH (rp:ResearchPaper {title: $paper_title})-[:HAS_SECTION]->(s:Section)-[:CONTAINS_KEY_POINT]->(kp:KeyPoint)
            RETURN s.title AS section, collect(kp.text) AS key_points
            """
            records, _, _ = self._driver.execute_query(query, paper_title=paper_title)
        
        return [record.data() for record in records]

    def get_key_sections(self, paper_title: str, top_k: int = 3) -> List[dict]:
        """Retrieve the key sections and their top key points from a given paper."""
        query = """
        MATCH (rp:ResearchPaper {title: $paper_title})-[:HAS_SECTION]->(s:Section)
        OPTIONAL MATCH (s)-[:CONTAINS_KEY_POINT]->(kp:KeyPoint)
        WITH s, collect(kp.text) AS key_points
        RETURN s.title AS section, s.summary AS summary, key_points
        ORDER BY size(key_points) DESC
        LIMIT $top_k
        """
        records, _, _ = self._driver.execute_query(query, paper_title=paper_title, top_k=top_k)
        return [record.data() for record in records]

    def get_linking_sections(self, paper_titles: List[str]) -> List[dict]:
        """Retrieve the relevant linking sections/topics between multiple papers."""
        query = """
        MATCH (rp:ResearchPaper)-[:HAS_KEYWORD]->(k:Keyword)<-[:HAS_KEYWORD]-(other_rp:ResearchPaper)
        WHERE rp.title IN $paper_titles AND other_rp.title IN $paper_titles AND rp <> other_rp
        WITH k, collect(DISTINCT rp.title) AS papers
        WHERE size(papers) > 1
        RETURN k.name AS common_keyword, papers
        """
        records, _, _ = self._driver.execute_query(query, paper_titles=paper_titles)
        return [record.data() for record in records]

    def get_papers_by_author(self, author_name: str) -> List[dict]:
        """Retrieve all papers written by a given author."""
        query = """
        MATCH (a:Author {name: $author_name})-[:AUTHORED]->(rp:ResearchPaper)
        RETURN rp.title AS title
        """
        records, _, _ = self._driver.execute_query(query, author_name=author_name)
        return [record.data() for record in records]
