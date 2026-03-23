from flask import Flask, render_template, redirect, url_for, request, flash
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from functools import wraps
from models import db, User, PasswordHistory, LoginIP
import os
import tkinter as tk
from tkinter import messagebox
from dotenv import load_dotenv
from urllib.parse import quote_plus
from db_checker import check_db_connection
from routes_products import products_bp
from errordb import errordb
from routes_profiles import profile_bp
import random
from models_products import Product, ProductCategory
from message import send_to_discord





load_dotenv()   

key = os.getenv("key")
print(f"clave => {key}")
app = Flask(__name__)
app.config['SECRET_KEY'] = key






DB_USER = os.getenv('DB_USER')


if not DB_USER or DB_USER == "none":
    errordb("Error — DB_USER",
                "La variable de entorno DB_USER no está creada o no está cargada.\n\n"
                "Si ya la creaste, prueba a cerrar y abrir la terminal o VSCode.")
    exit()

DB_PASSWORD = quote_plus(os.getenv('DB_PASSWORD'))
if not DB_PASSWORD or DB_PASSWORD == "none":
    errordb("Error — DB_PASSWORD",
                "La variable de entorno DB_PASSWORD no está creada o no está cargada.\n\n"
                "Si ya la creaste, prueba a cerrar y abrir la terminal o VSCode.")
    exit()

DB_HOST = os.getenv('DB_HOST')
if not DB_HOST or DB_HOST == "none":
    errordb("Error — DB_HOST",
                "La variable de entorno DB_HOST no está creada o no está cargada.\n\n"
                "Si ya la creaste, prueba a cerrar y abrir la terminal o VSCode.")
    exit()

DB_NAME = os.getenv('DB_NAME')
if not DB_NAME or DB_NAME == "none":
    errordb("Error — DB_NAME",
                "La variable de entorno DB_NAME no está creada o no está cargada.\n\n"
                "Si ya la creaste, prueba a cerrar y abrir la terminal o VSCode.")
    exit()

DB_NAME_PRODUCTS = os.getenv('DB_NAME_PRODUCTS')
if not DB_NAME_PRODUCTS or DB_NAME_PRODUCTS == "none":
    errordb("Error — DB_NAME_PRODUCTS",
                "La variable de entorno DB_NAME_PRODUCTS no está creada o no está cargada.\n\n"
                "Si ya la creaste, prueba a cerrar y abrir la terminal o VSCode.")
    exit()







app.config['SQLALCHEMY_DATABASE_URI'] = (
    f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}/{DB_NAME}"
)

app.config['SQLALCHEMY_BINDS'] = {
    'products': f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}/{DB_NAME_PRODUCTS}"
}




# crea una ventana para confirmar tanto el nombre de la DB como el user
def confirmar_inicio():
    root = tk.Tk()
    root.withdraw() 

    respuesta = messagebox.askokcancel(
        title="Confirmar DB",
        message=f"Base de datos: {DB_NAME}\nUsuario: {DB_USER}\n\n¿Quiere continuar?"
    )

    root.destroy()
    return respuesta

if not confirmar_inicio():
    print("Saliendo...")
    exit()

db.init_app(app)
app.register_blueprint(products_bp)
app.register_blueprint(profile_bp)
login_manager = LoginManager(app)
login_manager.login_view = 'login'  


check_db_connection(app, db)

if not check_db_connection(app, db, exit_on_error=False):
    errordb("Error — Conexión a la base de datos",
                f"No se pudo conectar a la base de datos.\n\n"
                f"Host: {DB_HOST}\nUsuario: {DB_USER}\n\n"
                "Comprueba que MariaDB esté en ejecución y que las credenciales sean correctas.")



with app.app_context():
    db.create_all()

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin:
            flash('No tienes permisos de administrador', 'danger')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
 
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user     = User.query.filter_by(username=username).first()
 
        if user and user.check_password(password):
            login_user(user, remember=request.form.get('remember'))
 
            
            ip = (request.headers.get('X-Forwarded-For', request.remote_addr)
                  .split(',')[0].strip())
            user.record_login(ip)
            db.session.commit()
 
            next_page = request.args.get('next')
            return redirect(next_page or url_for('index'))
 
        flash('Usuario o contraseña incorrectos', 'danger')
 
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))


@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('index'))

    if request.method == 'POST':
        username = request.form['username']
        email    = request.form['email']
        password = request.form['password']
        confirm  = request.form['confirm_password']

        # Comprobaciones
        if password != confirm:
            flash('Las contraseñas no coinciden', 'danger')
            return redirect(url_for('register'))

        if User.query.filter_by(username=username).first():
            flash('El nombre de usuario ya existe', 'danger')
            return redirect(url_for('register'))

        if User.query.filter_by(email=email).first():
            flash('El email ya está registrado', 'danger')
            return redirect(url_for('register'))

        # Crear usuario
        nuevo_usuario = User(username=username, email=email)
        nuevo_usuario.set_password(password)
        db.session.add(nuevo_usuario)
        db.session.commit()

        flash('Cuenta creada correctamente, ya puedes iniciar sesión', 'success')
        return redirect(url_for('login'))

    return render_template('register.html')

@app.route("/")
@login_required
def index():
    # 1. Obtenemos todas las categorías de la base de datos
    all_categories = ProductCategory.query.all()
    
    # 2. Seleccionamos hasta 5 categorías aleatorias
    # (Usamos min() para no dar error si hay menos de 5 creadas)
    selected_categories = random.sample(all_categories, min(len(all_categories), 5))
    
    categories_data = []
    
    # 3. Para cada categoría seleccionada, buscamos sus productos
    for cat in selected_categories:
        # Solo cogemos productos que estén disponibles (available=True)
        products_in_cat = Product.query.filter_by(category_id=cat.id, available=True).all()
        
        # Seleccionamos hasta 4 productos aleatorios por categoría para no saturar la vista
        random_prods = random.sample(products_in_cat, min(len(products_in_cat), 4))
        
        # Si la categoría tiene al menos un producto, la añadimos a la lista final
        if random_prods:
            # Le inyectamos los productos aleatorios al objeto de la categoría
            cat.random_products = random_prods
            categories_data.append(cat)
            
    # 4. Enviamos los datos al frontend
    return render_template("index.html", categories_data=categories_data)
@app.route('/admin')
@login_required
@admin_required  
def admin():
    users = User.query.all()
    return redirect ('/admin/products')
    return render_template('admin.html', users=users)   

@app.route("/terms")
def terms():
    return render_template("terms.html")

@app.route("/sample")
def sampple():
    return render_template("sample.html")


@app.route("/test")
def test():
    return render_template("a.html")



@app.route("/contact")
@login_required
def contact():
    return render_template("contact.html")

@app.route("/send-message", methods=["POST"])
@login_required
def handle_message():
    titulo = request.form.get("titulo")
    desarrollo = request.form.get("desarrollo")
    imagen = request.files.get("evidencia") # Captura el archivo si existe

    success, error = send_to_discord(titulo, desarrollo, imagen if imagen.filename != '' else None)

    if success:
        flash("Mensaje inyectado en la red con éxito.", "success")
    else:
        flash(f"Error de enlace: {error}", "danger")
        
    return redirect(url_for('contact'))



if __name__ == "__main__":
    app.run(debug=False, host="0.0.0.0", port=5500)
