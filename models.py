class Holiday:
    def __init__(self, name, local_name, date, holiday_type):
        self.name = name
        self.local_name = local_name
        self.date = date
        self.holiday_type = holiday_type

class Country:
    def __init__(self, country_code, name = ''):
        self.country_code = country_code
        self.name = name if name else self.country_code
        self.holidays = []

    def add_holiday(self, holiday: Holiday):
        self.holidays.append(holiday)