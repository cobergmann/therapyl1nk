"""P1 skeleton: resource model fields and conversion interfaces."""


class Resource:
    """One meditation or relaxation exercise."""

    def __init__(self, title, source, url, minutes, kind, tags, description='', resource_id=None):
        """Make a resource."""
        raise NotImplementedError

    def to_dict(self):
        """This resource as a dictionary."""
        raise NotImplementedError

    @classmethod
    def from_dict(cls, data):
        """Make a resource from a dictionary saved with to_dict()."""
        raise NotImplementedError
