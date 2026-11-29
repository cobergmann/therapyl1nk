from zipfile import Path

from app.models.mood import MoodEntry
from app.models.resource import Resource
from app.models.user import Patient


class ResourceService:
    """Read only, no session needed"""

    def __init__(self, catalog_path: Path):
        """Initialize the ResourceService with the path to the catalog of mental health services.
           Reads resources/meditations.json
        """
        raise NotImplementedError

    def search(self, keyword: str) -> list[Resource]:
        """Search for resources that match the given keyword in their name or description.
            Split the keyword into words, match each against title / tags / description, more matches
            rank higher.
        """
        raise NotImplementedError

    def open(self, resource: Resource) -> None:
        """Open the resource in the default web browser.
            webbrowser.open(resource.url)
        """
        raise NotImplementedError

    def recommend(self, patient: Patient, recent_moods: list[MoodEntry]) -> list[Resource]:
        """Recommend resources based on the patient's recent moods.
            
            For example, if the patient has been logging low moods, recommend resources that are tagged
            with "low mood" or "depression".
            If the patient has been logging high moods, recommend resources that are tagged with "high 
            mood" or "happiness".
        
            Extension. Map patient.conditions and recent moods to tags, rank by tag overlap, return the top 3.
        """
        raise NotImplementedError
