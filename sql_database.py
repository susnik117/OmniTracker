import sqlite3


class SQLManager:
    def __init__(self):
        self.con = sqlite3.connect('tasks.sql')
        self.cur = self.con.cursor()

    def close(self):
        self.con.close()
