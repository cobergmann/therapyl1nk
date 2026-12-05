"""Safety plan service: patients view and save their own Stanley & Brown safety plan."""


from app.services.base import BaseService
from app.models.safety_plan import SafetyPlan
from app.utils.constants import SAFETY_PLAN_STEPS, SAFETY_ITEM_MAX_LEN
from app.utils.errors import ValidationError
from app.utils.validators import validate_text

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

    def save_plan(self, steps):
        """Save the safety plan for the current patient."""
        self._require_active()
        keys = []
        for step in SAFETY_PLAN_STEPS:
            keys.append(step[0])
        for key in steps:
            if key not in keys:
                raise ValidationError(f"Invalid safety plan step: {key}")
        cleaned = self._cleaned(steps)
        plan = self.get_plan()
        if plan is None:
            plan = SafetyPlan(self.user.id, cleaned)
            plan.id = self.repo.add("safety_plans", plan.to_dict(), actor=self.user)
        else:
            plan.steps = cleaned
            self.repo.update("safety_plans", plan.to_dict(), actor=self.user)
        return plan

    def _cleaned(self, steps):
        """Remove blank items and extra spaces from each step."""
        cleaned_steps = {}
        for key, items in steps.items():
            cleaned_items = []
            for item in items:
                text = validate_text(item, max_len=SAFETY_ITEM_MAX_LEN)
                if len(text) > 0:
                    cleaned_items.append(text)
            cleaned_steps[key] = cleaned_items
        return cleaned_steps
