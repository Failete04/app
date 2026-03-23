"""
routes_profile.py
Blueprint para el perfil de usuario: ver/editar datos, dirección,
foto de perfil y cambio de contraseña con historial.
"""

import os
import uuid
from datetime import datetime

from flask import (Blueprint, render_template, redirect, url_for,
                   request, flash, current_app)
from flask_login import login_required, current_user

from models import db, User
from validator import validate_image

profile_bp = Blueprint('profile', __name__)

PROFILE_SUBFOLDER = os.path.join('static', 'uploads', 'profiles')


# ──────────────────────────────────────────────
#  Helpers
# ──────────────────────────────────────────────

def get_profile_upload_folder() -> str:
    folder = os.path.join(current_app.root_path, PROFILE_SUBFOLDER)
    os.makedirs(folder, exist_ok=True)
    return folder


def save_profile_pic(file_storage, old_filename: str | None) -> str | None:
    """Valida, guarda la nueva foto y borra la anterior. Devuelve el nuevo filename."""
    valid, error = validate_image(file_storage)
    if not valid:
        flash(error, 'danger')
        return None

    # Borra la foto anterior si existe
    if old_filename:
        old_path = os.path.join(get_profile_upload_folder(), old_filename)
        if os.path.exists(old_path):
            os.remove(old_path)

    ext      = file_storage.filename.rsplit('.', 1)[1].lower()
    filename = f"{uuid.uuid4().hex}.{ext}"
    file_storage.save(os.path.join(get_profile_upload_folder(), filename))
    return filename


# ──────────────────────────────────────────────
#  Vista principal del perfil
# ──────────────────────────────────────────────

@profile_bp.route('/profile')
@login_required
def profile():
    # Aviso de inactividad: solo si lleva >= 6 meses sin entrar (calculado en servidor)
    inactive = current_user.inactive_months()
    show_inactivity_warning = inactive is not None and inactive >= 6

    return render_template(
        'profile.html',
        user=current_user,
        show_inactivity_warning=show_inactivity_warning,
        inactive_months=round(inactive, 1) if inactive else None,
    )


# ──────────────────────────────────────────────
#  Editar datos básicos (username + email)
# ──────────────────────────────────────────────

@profile_bp.route('/profile/edit', methods=['POST'])
@login_required
def edit_profile():
    new_username = request.form.get('username', '').strip()
    new_email    = request.form.get('email', '').strip()

    if not new_username or not new_email:
        flash('El nombre de usuario y el email son obligatorios.', 'danger')
        return redirect(url_for('profile.profile'))

    # Comprueba duplicados (excluyendo al propio usuario)
    if new_username != current_user.username:
        if User.query.filter_by(username=new_username).first():
            flash('Ese nombre de usuario ya está en uso.', 'danger')
            return redirect(url_for('profile.profile'))

    if new_email != current_user.email:
        # Requiere contraseña para cambiar email
        confirm_pw = request.form.get('confirm_password_email', '').strip()
        if not confirm_pw or not current_user.check_password(confirm_pw):
            flash('Para cambiar el email debes confirmar tu contraseña actual.', 'danger')
            return redirect(url_for('profile.profile'))

        if User.query.filter_by(email=new_email).first():
            flash('Ese email ya está registrado.', 'danger')
            return redirect(url_for('profile.profile'))

    current_user.username = new_username
    current_user.email    = new_email
    db.session.commit()
    flash('Datos actualizados correctamente.', 'success')
    return redirect(url_for('profile.profile'))


# ──────────────────────────────────────────────
#  Cambiar contraseña
# ──────────────────────────────────────────────

@profile_bp.route('/profile/change-password', methods=['POST'])
@login_required
def change_password():
    current_pw  = request.form.get('current_password', '').strip()
    new_pw      = request.form.get('new_password', '').strip()
    confirm_pw  = request.form.get('confirm_new_password', '').strip()

    if not current_user.check_password(current_pw):
        flash('La contraseña actual no es correcta.', 'danger')
        return redirect(url_for('profile.profile'))

    if new_pw != confirm_pw:
        flash('Las nuevas contraseñas no coinciden.', 'danger')
        return redirect(url_for('profile.profile'))

    if len(new_pw) < 8:
        flash('La nueva contraseña debe tener al menos 8 caracteres.', 'danger')
        return redirect(url_for('profile.profile'))

    # Comprueba que no coincida con la actual
    if current_user.check_password(new_pw):
        flash('La nueva contraseña no puede ser igual a la actual.', 'danger')
        return redirect(url_for('profile.profile'))

    # Comprueba que no coincida con las 2 anteriores
    if current_user.password_used_before(new_pw):
        flash('La nueva contraseña no puede ser igual a ninguna de las 2 contraseñas anteriores.', 'danger')
        return redirect(url_for('profile.profile'))

    # Guarda la actual en historial y actualiza
    current_user.save_password_to_history()
    current_user.set_password(new_pw)
    db.session.commit()

    flash('Contraseña actualizada correctamente.', 'success')
    return redirect(url_for('profile.profile'))


# ──────────────────────────────────────────────
#  Editar dirección
# ──────────────────────────────────────────────

@profile_bp.route('/profile/edit-address', methods=['POST'])
@login_required
def edit_address():
    current_user.addr_street   = request.form.get('addr_street',   '').strip() or None
    current_user.addr_number   = request.form.get('addr_number',   '').strip() or None
    current_user.addr_floor    = request.form.get('addr_floor',    '').strip() or None
    current_user.addr_postcode = request.form.get('addr_postcode', '').strip() or None
    current_user.addr_province = request.form.get('addr_province', '').strip() or None
    current_user.addr_country  = request.form.get('addr_country',  '').strip() or None

    db.session.commit()
    flash('Dirección actualizada correctamente.', 'success')
    return redirect(url_for('profile.profile'))


# ──────────────────────────────────────────────
#  Foto de perfil
# ──────────────────────────────────────────────

@profile_bp.route('/profile/upload-pic', methods=['POST'])
@login_required
def upload_profile_pic():
    file = request.files.get('profile_pic')
    if not file or not file.filename:
        flash('No se seleccionó ninguna imagen.', 'warning')
        return redirect(url_for('profile.profile'))

    new_filename = save_profile_pic(file, current_user.profile_pic)
    if new_filename:
        current_user.profile_pic = new_filename
        db.session.commit()
        flash('Foto de perfil actualizada.', 'success')

    return redirect(url_for('profile.profile'))


@profile_bp.route('/profile/delete-pic', methods=['POST'])
@login_required
def delete_profile_pic():
    if current_user.profile_pic:
        path = os.path.join(get_profile_upload_folder(), current_user.profile_pic)
        if os.path.exists(path):
            os.remove(path)
        current_user.profile_pic = None
        db.session.commit()
        flash('Foto de perfil eliminada.', 'success')
    return redirect(url_for('profile.profile'))


# ──────────────────────────────────────────────
#  Admin: ver IPs de un usuario
# ──────────────────────────────────────────────

# ── Reemplaza las dos rutas de IPs al final de routes_profile.py ──

@profile_bp.route('/admin/ips')
@login_required
def admin_all_ips():
    if not current_user.is_admin:
        flash('No tienes permisos de administrador.', 'danger')
        return redirect(url_for('index'))

    query = request.args.get('q', '').strip()

    if query:
        all_users = User.query.filter(User.username.ilike(f'%{query}%')).order_by(User.username).all()
    else:
        all_users = User.query.order_by(User.username).all()

    # Lista de tuplas (user, ips) — últimas 50 IPs por usuario
    users = [
        (u, u.login_ips[:50])
        for u in all_users
    ]

    return render_template('admin_user_ips.html', users=users, query=query)