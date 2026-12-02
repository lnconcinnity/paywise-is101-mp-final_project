class PeriodLockedError(Exception):
    pass

class IntegrityError(Exception):
    pass

class DataFileError(Exception):
    pass

__all__ = ["PeriodLockedError", "IntegrityError", "DataFileError"]