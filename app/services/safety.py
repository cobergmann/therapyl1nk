from app.services.base import BaseService
from app.models.safety_plan import SafetyPlan

class SafetyService(BaseService):
    """Only patients can access/edit their own safety plans."""
    def __init__(self, repo, session):
        super().__init__(repo, session)
        self._require_role("patient")

    def get_plan(self):
        """Get the safety plan for the current patient, or None if they don't have one."""
        plans = self.repo.find("safety_plans", patient_id=self.user.id)
        if not plans:
            return None
        else:
            return SafetyPlan.from_dict(plans[0])
    