from dataclasses import dataclass


@dataclass
class Todo:
    name: str
    crit1: int = 0
    crit2: int = 0
    crit3: int = 0
    crit4: int = 0
    crit5: int = 0
    summa: int = 0
    description: str = ''

@dataclass
class Diary:
    name: str
    date_of_complete: str = ''
    days_of_week: str = ''
    description: str = ''
    time: str = '00:00'


@dataclass
class Schedule:
    name: str
    date: str
    time: str = '00:00'
    crit1: int = 0
    crit2: int = 0
    crit3: int = 0
    crit4: int = 0
    crit5: int = 0
    summa: int = 0
    description: str = ''


@dataclass
class Settings:
    is_crits_on: int
    is_quotes_on: int
    is_graph_on: int


@dataclass
class Criterions:
    id: int
    name: str
    min: int
    max: int
