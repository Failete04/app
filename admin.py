from app import app
from models import db, User

with app.app_context():
    admin = User(username='admin', email='admin@example.com', is_admin=True)
    admin.set_password('pass')
    db.session.add(admin)
    db.session.commit()
    print("Usuario admin creado correctamente")