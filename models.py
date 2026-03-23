from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

db = SQLAlchemy()


class User(UserMixin, db.Model):
    __tablename__ = 'user'

    id           = db.Column(db.Integer, primary_key=True)
    username     = db.Column(db.String(150), unique=True, nullable=False)
    email        = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(512), nullable=False)
    is_admin     = db.Column(db.Boolean, default=False, nullable=False)

    # Perfil
    profile_pic  = db.Column(db.String(300), nullable=True)   # filename en static/uploads/profiles/

    # Dirección (todos opcionales al registrarse)
    addr_street   = db.Column(db.String(200), nullable=True)
    addr_number   = db.Column(db.String(20),  nullable=True)
    addr_floor    = db.Column(db.String(50),  nullable=True)   # no requerido
    addr_postcode = db.Column(db.String(20),  nullable=True)
    addr_province = db.Column(db.String(100), nullable=True)
    addr_country  = db.Column(db.String(100), nullable=True)

    # Seguridad
    last_login   = db.Column(db.DateTime, nullable=True)

    # Relaciones
    password_history = db.relationship('PasswordHistory', backref='user',
                                       lazy=True, cascade='all, delete-orphan',
                                       order_by='PasswordHistory.created_at.desc()')
    login_ips        = db.relationship('LoginIP', backref='user',
                                       lazy=True, cascade='all, delete-orphan',
                                       order_by='LoginIP.created_at.desc()')

    # ── Contraseña ──────────────────────────────────────────────────

    def set_password(self, password: str):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    def password_used_before(self, new_password: str) -> bool:
        """Comprueba si la nueva contraseña coincide con alguna de las 2 anteriores."""
        history = (PasswordHistory.query
                   .filter_by(user_id=self.id)
                   .order_by(PasswordHistory.created_at.desc())
                   .limit(2)
                   .all())
        return any(check_password_hash(h.password_hash, new_password) for h in history)

    def save_password_to_history(self):
        """Guarda el hash actual en el historial (máximo 2 entradas anteriores)."""
        db.session.add(PasswordHistory(user_id=self.id, password_hash=self.password_hash))

        # Elimina las entradas más antiguas si hay más de 2
        all_history = (PasswordHistory.query
                       .filter_by(user_id=self.id)
                       .order_by(PasswordHistory.created_at.desc())
                       .all())
        for old in all_history[2:]:
            db.session.delete(old)

    # ── Actividad ────────────────────────────────────────────────────

    def record_login(self, ip: str):
        """Actualiza last_login y guarda la IP."""
        self.last_login = datetime.utcnow()
        db.session.add(LoginIP(user_id=self.id, ip_address=ip))

    def inactive_months(self) -> float | None:
        """Devuelve los meses transcurridos desde el último login (en el servidor)."""
        if not self.last_login:
            return None
        delta = datetime.utcnow() - self.last_login
        return delta.days / 30.44   # promedio días/mes

    def __repr__(self):
        return f'<User {self.username}>'


class PasswordHistory(db.Model):
    __tablename__ = 'password_history'

    id            = db.Column(db.Integer, primary_key=True)
    user_id       = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    password_hash = db.Column(db.String(512), nullable=False)
    created_at    = db.Column(db.DateTime, default=datetime.utcnow)


class LoginIP(db.Model):
    __tablename__ = 'login_ips'

    id         = db.Column(db.Integer, primary_key=True)
    user_id    = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    ip_address = db.Column(db.String(45), nullable=False)   # IPv4 + IPv6
    created_at = db.Column(db.DateTime, default=datetime.utcnow)