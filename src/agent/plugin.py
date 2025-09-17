from typing import List, Optional, Annotated
from semantic_kernel.functions import kernel_function
from ..graph.service import PaperSearchService

class PaperPlugin:
    def __init__(self, paper_search_service: PaperSearchService):
        self.paper_search_service = paper_search_service

    @kernel_function
    def get_paper_properties(self, paper_title: str) -> Annotated[dict, "Properties of a paper"]:
        """Retrieve the relevant properties of a given paper name."""
        return self.paper_search_service.get_paper_properties(paper_title)

    @kernel_function
    def get_key_points(self, paper_title: str, section_title: Optional[str] = None) -> Annotated[List[dict], "Key points from a paper"]:
        """Retrieve the key points from a given paper, optionally filtered by section."""
        return self.paper_search_service.get_key_points(paper_title, section_title)

    @kernel_function
    def get_key_sections(self, paper_title: str, top_k: int = 3) -> Annotated[List[dict], "Key sections from a paper"]:
        """Retrieve the key sections and their top key points from a given paper."""
        return self.paper_search_service.get_key_sections(paper_title, top_k)

    @kernel_function
    def get_linking_sections(self, paper_titles: List[str]) -> Annotated[List[dict], "Linking sections between papers"]:
        """Retrieve the relevant linking sections/topics between multiple papers."""
        return self.paper_search_service.get_linking_sections(paper_titles)

    @kernel_function
    def get_papers_by_author(self, author_name: str) -> Annotated[List[dict], "Papers by an author"]:
        """Retrieve all papers written by a given author."""
        return self.paper_search_service.get_papers_by_author(author_name)
