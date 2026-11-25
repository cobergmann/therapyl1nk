from app.services.base import BaseService

class SafetyService(BaseService):
    def __init__(self, repo, session):
        super().__init__(repo, session)
        self._require_role("patient")