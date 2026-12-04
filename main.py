from sys import argv, exit
from PyQt6.QtWidgets import QApplication

from sql_database import SQLManager
from OmniTracker import OmniTracker


def main():
    app = QApplication(argv)
    om = OmniTracker()

    nr = om.cur.execute('SELECT quote FROM phylosophy ORDER BY random() LIMIT 1').fetchone()
    r = ''.join(nr) if nr else ''
    om.phylosophy_browser.setHtml(f'<div style="text-align: center;"><h1>{r}</h1></div>')

    om.open('g')
    om.show()
    db = SQLManager()
    app.aboutToQuit.connect(db.close)
    exit(app.exec())

if __name__ == '__main__':
    main()