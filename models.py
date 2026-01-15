class Employee:
    def __init__(self):
        self.id = None
        self.full_name = ""
        self.institute = ""
        self.group = ""
        self.join_year = 0
        self.workplaces = []
        self.positions = []
        self.committees = []
        self.achievements = []

    def __str__(self):
        return self.full_name

    def to_dict(self):
        return {
            'ФИО': self.full_name,
            'Институт': self.institute or "Не указано",
            'Группа': self.group or "Не указано",
            'Год вступления': str(self.join_year) if self.join_year else "Не указано",
            'Места работы': ', '.join(self.workplaces) if self.workplaces else "Не указано",
            'Должности': ', '.join(self.positions) if self.positions else "Не указано",
            'Комитеты': ', '.join(self.committees) if self.committees else "Не указано",
            'Достижения': ', '.join(self.achievements) if self.achievements else "Не указано"
        }