'''Safety Plan model - Stanley & Brown 2012 Safety Planning Intervention.'''

class SafetyPlan:
    def __init__(self, patient_id, steps, plan_id=None):
        self.patient_id = patient_id
        self.steps = steps
        self.id = plan_id

    def to_dict(self):
        '''Convert the plan to a dictionary to save.'''
        return {
            "patient_id": self.patient_id,
            "steps": self.steps,
            "id": self.id
        }
         
    @classmethod
    def from_dict(cls, data):
        '''Load the plan from a dictionary.'''
        return cls(data["patient_id"],
                   data["steps"],
                   plan_id=data["id"])