from app import app, db
from sqlalchemy import text

with app.app_context():
    try:
        sql = text("ALTER TABLE donor ADD COLUMN approved BOOLEAN DEFAULT 0;")
        db.session.execute(sql)
        db.session.commit()
        print("تم إضافة العمود approved بنجاح.")
    except Exception as e:
        print("حدث خطأ:", e)
