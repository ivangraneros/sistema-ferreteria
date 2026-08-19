from database import DB
from ferreteria import AppFerreteria

if __name__ == "__main__":
    db = DB()
    app = AppFerreteria(db)
    app.mainloop()