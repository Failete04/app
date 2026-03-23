"""
db_checker.py
-------------
Librería para verificar la conexión a una base de datos MySQL con SQLAlchemy.
Uso:
    from db_checker import check_db_connection
    check_db_connection(app, db)
"""

from sqlalchemy import text
from sqlalchemy.exc import OperationalError, ProgrammingError
import sys

MYSQL_ERRORS = {
    1045: "Acceso denegado: usuario o contraseña incorrectos",
    1049: "La base de datos no existe",
    1142: "El usuario no tiene privilegios suficientes",
    1044: "Acceso denegado a la base de datos para este usuario",
    1130: "El host no tiene permiso para conectarse al servidor",
    2003: "No se puede conectar al servidor (host incorrecto o servidor caído)",
    2005: "Hostname desconocido o no resuelve",
    2006: "El servidor MySQL ha cerrado la conexión",
    2013: "Se perdió la conexión durante la consulta",
}


def check_db_connection(app, db, exit_on_error=True):
    """
    Verifica la conexión a la base de datos.

    Args:
        app:            Instancia de Flask
        db:             Instancia de SQLAlchemy
        exit_on_error:  Si es True, llama a sys.exit() en caso de error (default: True)

    Returns:
        True si la conexión es exitosa, False si falla (solo si exit_on_error=False)
    """
  

    with app.app_context():
        try:
            with db.engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            print("✅ Conexión exitosa a la base de datos")
            return True

        except OperationalError as e:
            error_code = e.orig.args[0] if e.orig and e.orig.args else None
            message = MYSQL_ERRORS.get(error_code, f"Error operacional desconocido")
            print(f"❌ [{error_code}] {message}")
            print(f"   Detalle: {e.orig.args[1] if e.orig and len(e.orig.args) > 1 else str(e)}")

        except ProgrammingError as e:
            error_code = e.orig.args[0] if e.orig and e.orig.args else None
            message = MYSQL_ERRORS.get(error_code, "Error de permisos o SQL")
            print(f"❌ [{error_code}] {message}")
            print(f"   Detalle: {e.orig.args[1] if e.orig and len(e.orig.args) > 1 else str(e)}")

        except Exception as e:
            print(f"❌ Error inesperado al conectar con la base de datos: {str(e)}")

        if exit_on_error:
            sys.exit(1)
        return False