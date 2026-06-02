"""
AGENDA DE CONTACTOS - Aplicación Principal
Compatible con: Manjaro Linux y Kubuntu
Tecnología: Python Flask + SQLite
ACTUALIZACIÓN: Envío de correo al registrarse (Gmail SMTP)
"""

from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash, send_file
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import sqlite3, os, io, csv, json, smtplib, ssl, imaplib, uuid, threading, time
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.header import decode_header as _decode_header
import email as _email_lib
from datetime import datetime, timedelta
from functools import wraps
import re

app = Flask(__name__)
app.secret_key = 'agenda_contactos_secret_key_2024_cambiar_en_produccion'


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'instance', 'agenda.db')
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
MAX_LOGIN_ATTEMPTS = 5
LOCKOUT_MINUTES = 15

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024  # 5MB

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(os.path.join(BASE_DIR, 'instance'), exist_ok=True)



EMAIL_HOST = 'smtp.gmail.com'
EMAIL_PORT = 587
EMAIL_ADDRESS = 'JrCayetano77@gmail.com'      # 
EMAIL_PASSWORD = 'aqye qovv nvyk kndy'   # 
EMAIL_ENABLED = True                      # 


def send_welcome_email(destinatario_email, nombre_completo, username):
    """
    Envía correo de bienvenida al nuevo usuario registrado.
    Usa Gmail SMTP con TLS (puerto 587).
    Retorna True si se envió correctamente, False en caso de error.
    """
    if not EMAIL_ENABLED:
        return True

    try:
        # Mensaje con soporte HTML y texto plano
        msg = MIMEMultipart('alternative')
        msg['Subject'] = '✅ Bienvenido a AgendaPro'
        msg['From'] = f'AgendaPro <{EMAIL_ADDRESS}>'
        msg['To'] = destinatario_email

        # Versión texto plano (fallback)
        texto_plano = f"""
Hola {nombre_completo},

¡Tu cuenta en AgendaPro ha sido creada exitosamente!

Datos de tu cuenta:
  Usuario: {username}
  Email:   {destinatario_email}

Ya puedes iniciar sesión en: http://localhost:5000

Si no realizaste este registro, ignora este mensaje.

— El equipo de AgendaPro
        """

        # Versión HTML
        texto_html = f"""
<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8">
  <style>
    body {{ font-family: Arial, sans-serif; background: #f4f4f4; margin: 0; padding: 20px; }}
    .container {{ max-width: 500px; margin: auto; background: white;
                  border-radius: 10px; overflow: hidden;
                  box-shadow: 0 2px 10px rgba(0,0,0,0.1); }}
    .header {{ background: linear-gradient(135deg, #4A90D9, #357ABD);
               color: white; padding: 30px; text-align: center; }}
    .header h1 {{ margin: 0; font-size: 28px; }}
    .header p  {{ margin: 5px 0 0; opacity: 0.85; }}
    .body {{ padding: 30px; }}
    .body h2 {{ color: #333; }}
    .info-box {{ background: #f0f7ff; border-left: 4px solid #4A90D9;
                 border-radius: 5px; padding: 15px; margin: 20px 0; }}
    .info-box p {{ margin: 5px 0; color: #444; }}
    .info-box strong {{ color: #357ABD; }}
    .btn {{ display: inline-block; background: #4A90D9; color: white;
             padding: 12px 28px; border-radius: 6px; text-decoration: none;
             font-weight: bold; margin-top: 15px; }}
    .footer {{ text-align: center; padding: 20px; color: #999; font-size: 13px; }}
  </style>
</head>
<body>
  <div class="container">
    <div class="header">
      <h1>📇 AgendaPro</h1>
      <p>Sistema de Agenda de Contactos</p>
    </div>
    <div class="body">
      <h2>¡Bienvenido, {nombre_completo}! 🎉</h2>
      <p>Tu cuenta ha sido creada exitosamente. Ya puedes iniciar sesión y comenzar a gestionar tus contactos.</p>

      <div class="info-box">
        <p><strong>👤 Usuario:</strong> {username}</p>
        <p><strong>📧 Email:</strong> {destinatario_email}</p>
        <p><strong>📅 Registro:</strong> {datetime.now().strftime('%d/%m/%Y %H:%M')}</p>
      </div>

      <a href="http://localhost:5000" class="btn">Iniciar Sesión →</a>

      <p style="margin-top:25px; color:#777; font-size:13px;">
        Si no realizaste este registro, puedes ignorar este mensaje.
      </p>
    </div>
    <div class="footer">
      AgendaPro · Sistema de Gestión de Contactos<br>
      Desarrollado con Python Flask + SQLite
    </div>
  </div>
</body>
</html>
        """

        msg.attach(MIMEText(texto_plano, 'plain', 'utf-8'))
        msg.attach(MIMEText(texto_html, 'html', 'utf-8'))

        # Conexión segura con TLS
        context = ssl.create_default_context()
        with smtplib.SMTP(EMAIL_HOST, EMAIL_PORT, timeout=15) as servidor:
            servidor.ehlo()
            servidor.starttls(context=context)
            servidor.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
            servidor.sendmail(EMAIL_ADDRESS, destinatario_email, msg.as_string())

        print(f"[EMAIL] Correo de bienvenida enviado a {destinatario_email}")
        return True

    except smtplib.SMTPAuthenticationError as e:
        print(f"[EMAIL ERROR] Credenciales incorrectas: {e}")
        return False
    except smtplib.SMTPRecipientsRefused as e:
        print(f"[EMAIL ERROR] Destinatario rechazado ({destinatario_email}): {e}")
        return False
    except smtplib.SMTPException as e:
        print(f"[EMAIL ERROR] Error SMTP: {e}")
        return False
    except Exception as e:
        print(f"[EMAIL ERROR] Error inesperado ({type(e).__name__}): {e}")
        return False


def send_contact_email(contacto_email, nombre, apellido, agregado_por):
    """
    Envía un correo de bienvenida al contacto recién agregado a la agenda.
    """
    if not EMAIL_ENABLED or not contacto_email:
        return False

    nombre_completo = f"{nombre} {apellido}".strip()

    try:
        msg = MIMEMultipart('alternative')
        msg['Subject'] = '📇 ¡Has sido agregado a AgendaPro!'
        msg['From']    = f'AgendaPro <{EMAIL_ADDRESS}>'
        msg['To']      = contacto_email

        texto_plano = f"""
Hola {nombre_completo},

{agregado_por} te ha agregado como contacto en AgendaPro,
su sistema de agenda de contactos personal.

Fecha: {datetime.now().strftime('%d/%m/%Y a las %H:%M')}

— El equipo de AgendaPro
Universidad Mariano Gálvez de Guatemala
        """

        texto_html = f"""<!DOCTYPE html>
<html lang="es">
<head><meta charset="UTF-8">
<style>
  * {{ margin:0; padding:0; box-sizing:border-box; }}
  body {{ font-family:'Segoe UI',Arial,sans-serif; background:#f0f4ff; padding:30px 10px; }}
  .wrap {{ max-width:520px; margin:auto; border-radius:18px; overflow:hidden;
           box-shadow:0 8px 40px rgba(59,91,219,.18); }}
  /* Header */
  .hdr {{ background:linear-gradient(135deg,#3b5bdb 0%,#7c3aed 100%);
          padding:40px 30px 35px; text-align:center; position:relative; overflow:hidden; }}
  .hdr::before {{ content:''; position:absolute; top:-50px; right:-50px;
                  width:180px; height:180px; border-radius:50%;
                  background:rgba(255,255,255,.08); }}
  .hdr::after  {{ content:''; position:absolute; bottom:-60px; left:-30px;
                  width:160px; height:160px; border-radius:50%;
                  background:rgba(255,255,255,.06); }}
  .hdr-logo {{ font-size:3.5rem; position:relative; z-index:1; }}
  .hdr h1   {{ color:#fff; font-size:1.6rem; font-weight:700; margin:.4rem 0 .2rem;
               position:relative; z-index:1; }}
  .hdr p    {{ color:rgba(255,255,255,.8); font-size:.9rem; position:relative; z-index:1; }}
  /* Body */
  .body {{ background:#fff; padding:35px 30px; }}
  .greeting {{ font-size:1.2rem; font-weight:700; color:#1a1f36; margin-bottom:.5rem; }}
  .desc     {{ color:#4a5578; font-size:.92rem; line-height:1.7; margin-bottom:1.5rem; }}
  /* Info box */
  .info-box {{ background:#eef1ff; border-left:4px solid #3b5bdb;
               border-radius:8px; padding:18px 20px; margin-bottom:1.5rem; }}
  .info-row {{ display:flex; align-items:center; gap:10px;
               padding:5px 0; font-size:.88rem; color:#2d3748; }}
  .info-row strong {{ color:#3b5bdb; min-width:90px; }}
  /* Badge */
  .badge-pill {{ display:inline-block; background:linear-gradient(135deg,#3b5bdb,#7c3aed);
                 color:#fff; padding:.35rem 1.1rem; border-radius:999px;
                 font-size:.82rem; font-weight:600; margin-bottom:1.5rem; }}
  /* Footer */
  .ftr {{ background:#f8faff; border-top:1px solid #e8edf8;
          padding:20px 30px; text-align:center; }}
  .ftr-brand {{ font-weight:700; color:#3b5bdb; font-size:1rem; margin-bottom:.3rem; }}
  .ftr-info  {{ color:#8892aa; font-size:.78rem; line-height:1.6; }}
</style>
</head>
<body>
<div class="wrap">
  <div class="hdr">
    <div class="hdr-logo">📇</div>
    <h1>AgendaPro</h1>
    <p>Sistema de Agenda de Contactos</p>
  </div>
  <div class="body">
    <p class="greeting">¡Hola, {nombre_completo}! 👋</p>
    <p class="desc">
      <strong>{agregado_por}</strong> te ha agregado como contacto en su
      agenda personal <strong>AgendaPro</strong>.<br>
      Esto significa que tu información de contacto ha sido guardada de
      forma segura en su agenda digital.
    </p>

    <div class="info-box">
      <div class="info-row"><strong>👤 Nombre:</strong> {nombre_completo}</div>
      <div class="info-row"><strong>📧 Email:</strong> {contacto_email}</div>
      <div class="info-row"><strong>📅 Fecha:</strong> {datetime.now().strftime('%d/%m/%Y — %H:%M')}</div>
      <div class="info-row"><strong>👤 Agregado por:</strong> {agregado_por}</div>
    </div>

    <span class="badge-pill">✅ Contacto registrado exitosamente</span>

    <p style="color:#8892aa;font-size:.82rem;line-height:1.6;">
      Si no conoces a <strong>{agregado_por}</strong> o crees que esto fue
      un error, puedes ignorar este mensaje con total tranquilidad.
    </p>
  </div>
  <div class="ftr">
    <div class="ftr-brand">📇 AgendaPro</div>
    <div class="ftr-info">
      Universidad Mariano Gálvez de Guatemala<br>
      Sistemas Operativos II · Ing. MA. Erick Alvarez<br>
      Desarrollado por Jose Alberto Cayetano Fuentes
    </div>
  </div>
</div>
</body>
</html>"""

        msg.attach(MIMEText(texto_plano, 'plain', 'utf-8'))
        msg.attach(MIMEText(texto_html,  'html',  'utf-8'))

        context = ssl.create_default_context()
        with smtplib.SMTP(EMAIL_HOST, EMAIL_PORT, timeout=15) as servidor:
            servidor.ehlo()
            servidor.starttls(context=context)
            servidor.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
            servidor.sendmail(EMAIL_ADDRESS, contacto_email, msg.as_string())

        print(f"[EMAIL] Correo de contacto enviado a {contacto_email}")
        return True

    except smtplib.SMTPRecipientsRefused:
        print(f"[EMAIL ERROR] Email inválido o rechazado: {contacto_email}")
        return False
    except Exception as e:
        print(f"[EMAIL ERROR] {type(e).__name__}: {e}")
        return False


# ============================================================
# BASE DE DATOS
# ============================================================
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    """Inicializa la base de datos desde schema.sql"""
    schema_path = os.path.join(BASE_DIR, 'schema.sql')
    if not os.path.exists(schema_path):
        print(f"[ERROR] No se encontró schema.sql en: {schema_path}")
        return

    with get_db() as conn:
        with open(schema_path, 'r', encoding='utf-8') as f:
            conn.executescript(f.read())

        # Actualizar contraseña del admin con hash real de werkzeug
        admin = conn.execute("SELECT id FROM usuarios WHERE username='admin'").fetchone()
        if admin:
            h = generate_password_hash('Admin123!')
            conn.execute("UPDATE usuarios SET password_hash=? WHERE username='admin'", (h,))
        conn.commit()
    print(f"[DB] Base de datos inicializada en: {DB_PATH}")

def audit_log(usuario_id, accion, tabla=None, registro_id=None, detalle=None):
    try:
        with get_db() as conn:
            conn.execute(
                "INSERT INTO bitacora_auditoria (usuario_id,accion,tabla_afectada,registro_id,detalle,ip_address) VALUES (?,?,?,?,?,?)",
                (usuario_id, accion, tabla, registro_id, detalle, request.remote_addr)
            )
            conn.commit()
    except:
        pass

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def validate_password(password):
    errors = []
    if len(password) < 8:
        errors.append("Mínimo 8 caracteres")
    if not re.search(r'[A-Z]', password):
        errors.append("Al menos una mayúscula")
    if not re.search(r'[a-z]', password):
        errors.append("Al menos una minúscula")
    if not re.search(r'\d', password):
        errors.append("Al menos un número")
    if not re.search(r'[!@#$%^&*(),.?":{}|<>_\-]', password):
        errors.append("Al menos un carácter especial")
    return errors

# ============================================================
# DECORADORES
# ============================================================
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        if session.get('rol') != 'administrador':
            flash('Acceso denegado. Se requiere rol de administrador.', 'danger')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated

# ============================================================
# AUTENTICACIÓN
# ============================================================
@app.route('/', methods=['GET', 'POST'])
@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))

    error = None
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        if not username or not password:
            error = 'Por favor complete todos los campos.'
        else:
            with get_db() as conn:
                user = conn.execute(
                    "SELECT u.*, r.nombre as rol_nombre FROM usuarios u JOIN roles r ON u.rol_id=r.id WHERE u.username=? AND u.activo=1",
                    (username,)
                ).fetchone()

                if user:
                    if user['bloqueado_hasta']:
                        blocked_until = datetime.fromisoformat(user['bloqueado_hasta'])
                        if datetime.now() < blocked_until:
                            remaining = int((blocked_until - datetime.now()).total_seconds() / 60) + 1
                            error = f'Cuenta bloqueada. Intente en {remaining} minutos.'
                        else:
                            conn.execute("UPDATE usuarios SET intentos_fallidos=0, bloqueado_hasta=NULL WHERE id=?", (user['id'],))
                            conn.commit()
                            user = conn.execute(
                                "SELECT u.*, r.nombre as rol_nombre FROM usuarios u JOIN roles r ON u.rol_id=r.id WHERE u.username=?",
                                (username,)
                            ).fetchone()

                    if not error:
                        if check_password_hash(user['password_hash'], password):
                            conn.execute("UPDATE usuarios SET intentos_fallidos=0, bloqueado_hasta=NULL WHERE id=?", (user['id'],))
                            conn.commit()
                            session['user_id'] = user['id']
                            session['username'] = user['username']
                            session['nombre'] = user['nombre_completo']
                            session['rol'] = user['rol_nombre']
                            session['email'] = user['email']
                            audit_log(user['id'], 'LOGIN', detalle='Inicio de sesión exitoso')
                            return redirect(url_for('dashboard'))
                        else:
                            intentos = (user['intentos_fallidos'] or 0) + 1
                            if intentos >= MAX_LOGIN_ATTEMPTS:
                                locked_until = datetime.now() + timedelta(minutes=LOCKOUT_MINUTES)
                                conn.execute(
                                    "UPDATE usuarios SET intentos_fallidos=?, bloqueado_hasta=? WHERE id=?",
                                    (intentos, locked_until.isoformat(), user['id'])
                                )
                                error = f'Cuenta bloqueada por {LOCKOUT_MINUTES} minutos tras {MAX_LOGIN_ATTEMPTS} intentos fallidos.'
                            else:
                                conn.execute("UPDATE usuarios SET intentos_fallidos=? WHERE id=?", (intentos, user['id']))
                                remaining_attempts = MAX_LOGIN_ATTEMPTS - intentos
                                error = f'Credenciales incorrectas. {remaining_attempts} intentos restantes.'
                            conn.commit()
                            audit_log(user['id'], 'LOGIN_FAILED', detalle=f'Intento fallido #{intentos}')
                else:
                    error = 'Usuario no encontrado o cuenta inactiva.'

    with get_db() as conn:
        preguntas = conn.execute("SELECT * FROM preguntas_secretas").fetchall()

    return render_template('login.html', error=error, preguntas=preguntas)


@app.route('/registro', methods=['POST'])
def registro():
    data = request.form
    username  = data.get('reg_username', '').strip()
    email     = data.get('reg_email', '').strip()
    nombre    = data.get('reg_nombre', '').strip()
    password  = data.get('reg_password', '')
    confirm   = data.get('reg_confirm', '')
    pregunta_id = data.get('reg_pregunta_id')
    respuesta = data.get('reg_respuesta', '').strip().lower()

    errors = []
    if not all([username, email, nombre, password, confirm, pregunta_id, respuesta]):
        errors.append('Todos los campos son requeridos.')
    if password != confirm:
        errors.append('Las contraseñas no coinciden.')
    pw_errors = validate_password(password)
    if pw_errors:
        errors.extend(pw_errors)

    if errors:
        flash('|'.join(errors), 'danger')
        return redirect(url_for('login'))

    with get_db() as conn:
        existing = conn.execute(
            "SELECT id FROM usuarios WHERE username=? OR email=?", (username, email)
        ).fetchone()
        if existing:
            flash('El usuario o email ya existe.', 'danger')
            return redirect(url_for('login'))

        h  = generate_password_hash(password)
        rh = generate_password_hash(respuesta)
        conn.execute(
            "INSERT INTO usuarios (username, email, password_hash, nombre_completo, rol_id, pregunta_secreta_id, respuesta_secreta_hash) VALUES (?,?,?,?,2,?,?)",
            (username, email, h, nombre, pregunta_id, rh)
        )
        conn.commit()
        audit_log(None, 'REGISTRO', 'usuarios', detalle=f'Nuevo usuario: {username}')

    # ✅ Enviar correo de bienvenida DESPUÉS de guardar en DB
    correo_ok = send_welcome_email(email, nombre, username)

    if correo_ok:
        flash(f'¡Registro exitoso! Se envió un correo de bienvenida a {email}. Revisa también la carpeta de spam.', 'success')
    else:
        flash('¡Registro exitoso! No se pudo enviar el correo de bienvenida (revisa la configuración SMTP en app.py).', 'warning')
    return redirect(url_for('login'))


@app.route('/recuperar', methods=['POST'])
def recuperar_password():
    username  = request.form.get('rec_username', '').strip()
    respuesta = request.form.get('rec_respuesta', '').strip().lower()
    nueva     = request.form.get('rec_nueva', '')
    confirm   = request.form.get('rec_confirm', '')

    if not all([username, respuesta, nueva, confirm]):
        flash('Complete todos los campos de recuperación.', 'danger')
        return redirect(url_for('login'))
    if nueva != confirm:
        flash('Las contraseñas no coinciden.', 'danger')
        return redirect(url_for('login'))
    pw_errors = validate_password(nueva)
    if pw_errors:
        flash(' | '.join(pw_errors), 'danger')
        return redirect(url_for('login'))

    with get_db() as conn:
        user = conn.execute("SELECT * FROM usuarios WHERE username=?", (username,)).fetchone()
        if not user or not user['respuesta_secreta_hash']:
            flash('Usuario no encontrado o sin pregunta secreta configurada.', 'danger')
            return redirect(url_for('login'))
        if not check_password_hash(user['respuesta_secreta_hash'], respuesta):
            flash('Respuesta incorrecta.', 'danger')
            return redirect(url_for('login'))

        h = generate_password_hash(nueva)
        conn.execute("UPDATE usuarios SET password_hash=? WHERE id=?", (h, user['id']))
        conn.commit()
        audit_log(user['id'], 'PASSWORD_RESET', 'usuarios', user['id'])
        flash('Contraseña actualizada correctamente. Inicie sesión.', 'success')

    return redirect(url_for('login'))


@app.route('/logout')
def logout():
    if 'user_id' in session:
        audit_log(session['user_id'], 'LOGOUT')
    session.clear()
    return redirect(url_for('login'))

# ============================================================
# DASHBOARD
# ============================================================
@app.route('/dashboard')
@login_required
def dashboard():
    uid  = session['user_id']
    rol  = session.get('rol', '')

    with get_db() as conn:
        # ── Datos comunes ──
        total_contactos  = conn.execute("SELECT COUNT(*) FROM contactos WHERE usuario_id=? AND eliminado=0", (uid,)).fetchone()[0]
        total_categorias = conn.execute("SELECT COUNT(*) FROM categorias WHERE es_predefinida=1 OR usuario_id=?", (uid,)).fetchone()[0]
        favoritos        = conn.execute("SELECT COUNT(*) FROM contactos WHERE usuario_id=? AND favorito=1 AND eliminado=0", (uid,)).fetchone()[0]
        recientes        = conn.execute(
            """SELECT c.*, GROUP_CONCAT(cat.nombre) as categorias
               FROM contactos c
               LEFT JOIN contacto_categorias cc ON c.id=cc.contacto_id
               LEFT JOIN categorias cat ON cc.categoria_id=cat.id
               WHERE c.usuario_id=? AND c.eliminado=0
               GROUP BY c.id ORDER BY c.fecha_modificacion DESC LIMIT 5""", (uid,)
        ).fetchall()
        por_categoria    = conn.execute(
            """SELECT cat.nombre, cat.color, cat.icono, COUNT(cc.contacto_id) as total
               FROM categorias cat
               LEFT JOIN contacto_categorias cc ON cat.id=cc.categoria_id
               LEFT JOIN contactos c ON cc.contacto_id=c.id AND c.usuario_id=? AND c.eliminado=0
               WHERE cat.es_predefinida=1 OR cat.usuario_id=?
               GROUP BY cat.id ORDER BY total DESC LIMIT 6""", (uid, uid)
        ).fetchall()
        cumpleanos       = conn.execute(
            """SELECT nombre, apellido, fecha_cumpleanos
               FROM contactos WHERE usuario_id=? AND eliminado=0 AND fecha_cumpleanos IS NOT NULL
               ORDER BY strftime('%m-%d', fecha_cumpleanos) LIMIT 5""", (uid,)
        ).fetchall()

        if rol == 'administrador':
            # ── Datos exclusivos del admin ──
            total_usuarios   = conn.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0]
            usuarios_activos = conn.execute("SELECT COUNT(*) FROM usuarios WHERE activo=1").fetchone()[0]
            total_global_contactos = conn.execute("SELECT COUNT(*) FROM contactos WHERE eliminado=0").fetchone()[0]
            en_papelera      = conn.execute("SELECT COUNT(*) FROM contactos WHERE eliminado=1").fetchone()[0]
            total_bitacora   = conn.execute("SELECT COUNT(*) FROM bitacora_auditoria").fetchone()[0]

            usuarios_lista   = conn.execute(
                """SELECT u.id, u.nombre_completo, u.username, u.email, u.activo,
                          r.nombre as rol,
                          COUNT(c.id) as num_contactos,
                          u.fecha_creacion
                   FROM usuarios u
                   JOIN roles r ON u.rol_id=r.id
                   LEFT JOIN contactos c ON c.usuario_id=u.id AND c.eliminado=0
                   GROUP BY u.id ORDER BY u.fecha_creacion DESC"""
            ).fetchall()

            actividad_reciente = conn.execute(
                """SELECT b.accion, b.detalle, b.fecha, u.nombre_completo, u.username
                   FROM bitacora_auditoria b
                   LEFT JOIN usuarios u ON b.usuario_id=u.id
                   ORDER BY b.fecha DESC LIMIT 8"""
            ).fetchall()

            contactos_por_usuario = conn.execute(
                """SELECT u.nombre_completo, COUNT(c.id) as total
                   FROM usuarios u
                   LEFT JOIN contactos c ON c.usuario_id=u.id AND c.eliminado=0
                   GROUP BY u.id ORDER BY total DESC"""
            ).fetchall()

            # Chart data — activity last 7 days
            act_7dias = conn.execute(
                """SELECT DATE(fecha) as dia, COUNT(*) as cnt
                   FROM bitacora_auditoria
                   WHERE fecha >= DATE('now','-6 days')
                   GROUP BY dia ORDER BY dia"""
            ).fetchall()
            # Chart data — logins last 7 days
            logins_7dias = conn.execute(
                """SELECT DATE(fecha) as dia, COUNT(*) as cnt
                   FROM bitacora_auditoria
                   WHERE accion='LOGIN' AND fecha >= DATE('now','-6 days')
                   GROUP BY dia ORDER BY dia"""
            ).fetchall()
            # Chart data — action breakdown for pie
            acciones_breakdown = conn.execute(
                "SELECT accion, COUNT(*) as cnt FROM bitacora_auditoria GROUP BY accion ORDER BY cnt DESC LIMIT 8"
            ).fetchall()
            # Registros nuevos last 7 days
            nuevos_contactos_7dias = conn.execute(
                """SELECT DATE(fecha_creacion) as dia, COUNT(*) as cnt
                   FROM contactos WHERE eliminado=0
                   AND fecha_creacion >= DATE('now','-6 days')
                   GROUP BY dia ORDER BY dia"""
            ).fetchall()

            return render_template('dashboard_admin.html',
                total_contactos=total_contactos,
                total_categorias=total_categorias,
                favoritos=favoritos,
                total_usuarios=total_usuarios,
                usuarios_activos=usuarios_activos,
                usuarios_inactivos=total_usuarios - usuarios_activos,
                total_global_contactos=total_global_contactos,
                en_papelera=en_papelera,
                total_bitacora=total_bitacora,
                usuarios_lista=usuarios_lista,
                actividad_reciente=actividad_reciente,
                contactos_por_usuario=contactos_por_usuario,
                recientes=recientes,
                por_categoria=por_categoria,
                act_7dias=act_7dias,
                logins_7dias=logins_7dias,
                acciones_breakdown=acciones_breakdown,
                nuevos_contactos_7dias=nuevos_contactos_7dias,
            )

    return render_template('dashboard.html',
        total_contactos=total_contactos,
        total_categorias=total_categorias,
        favoritos=favoritos,
        recientes=recientes,
        por_categoria=por_categoria,
        cumpleanos=cumpleanos,
    )

# ============================================================
# CONTACTOS
# ============================================================
@app.route('/contactos')
@login_required
def listar_contactos():
    uid = session['user_id']
    q = request.args.get('q', '')
    cat_id = request.args.get('categoria', '')
    solo_favoritos = request.args.get('favoritos', '')

    with get_db() as conn:
        query = """SELECT c.*, GROUP_CONCAT(DISTINCT cat.nombre) as categorias,
                   GROUP_CONCAT(DISTINCT cat.color) as cat_colores,
                   GROUP_CONCAT(DISTINCT cat.icono) as cat_iconos
                   FROM contactos c
                   LEFT JOIN contacto_categorias cc ON c.id=cc.contacto_id
                   LEFT JOIN categorias cat ON cc.categoria_id=cat.id
                   WHERE c.usuario_id=? AND c.eliminado=0"""
        params = [uid]

        if q:
            query += " AND (c.nombre LIKE ? OR c.apellido LIKE ? OR c.telefono LIKE ? OR c.email LIKE ?)"
            params.extend([f'%{q}%', f'%{q}%', f'%{q}%', f'%{q}%'])
        if cat_id:
            query += " AND cc.categoria_id=?"
            params.append(cat_id)
        if solo_favoritos:
            query += " AND c.favorito=1"

        query += " GROUP BY c.id ORDER BY c.nombre"
        contactos = conn.execute(query, params).fetchall()
        categorias = conn.execute("SELECT * FROM categorias WHERE es_predefinida=1 ORDER BY nombre").fetchall()

    swal = session.pop('swal', None)
    return render_template('contactos.html', contactos=contactos, categorias=categorias,
                           q=q, cat_id=cat_id, solo_favoritos=solo_favoritos, swal=swal)

@app.route('/contactos/agregar', methods=['GET', 'POST'])
@login_required
def agregar_contacto():
    uid = session['user_id']
    with get_db() as conn:
        categorias = conn.execute("SELECT * FROM categorias WHERE es_predefinida=1 ORDER BY nombre").fetchall()
        etiquetas  = conn.execute("SELECT * FROM etiquetas WHERE usuario_id=?", (uid,)).fetchall()

    if request.method == 'POST':
        nombre = request.form.get('nombre', '').strip()
        if not nombre:
            flash('El nombre es obligatorio.', 'danger')
            return render_template('form_contacto.html', categorias=categorias, etiquetas=etiquetas, contacto=None)

        imagen_path = None
        if 'imagen' in request.files:
            file = request.files['imagen']
            if file and file.filename and allowed_file(file.filename):
                filename = secure_filename(f"{uid}_{datetime.now().strftime('%Y%m%d%H%M%S')}_{file.filename}")
                file.save(os.path.join(UPLOAD_FOLDER, filename))
                imagen_path = filename

        with get_db() as conn:
            cur = conn.execute(
                """INSERT INTO contactos (usuario_id, nombre, apellido, email, telefono, telefono_alt,
                   empresa, cargo, direccion, ciudad, notas, imagen_path, favorito, fecha_cumpleanos)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (uid, nombre, request.form.get('apellido'), request.form.get('email'),
                 request.form.get('telefono'), request.form.get('telefono_alt'),
                 request.form.get('empresa'), request.form.get('cargo'),
                 request.form.get('direccion'), request.form.get('ciudad'),
                 request.form.get('notas'), imagen_path,
                 1 if request.form.get('favorito') else 0,
                 request.form.get('fecha_cumpleanos') or None)
            )
            contacto_id = cur.lastrowid
            for cat_id in request.form.getlist('categorias'):
                conn.execute("INSERT OR IGNORE INTO contacto_categorias VALUES (?,?)", (contacto_id, cat_id))
            for et_id in request.form.getlist('etiquetas'):
                conn.execute("INSERT OR IGNORE INTO contacto_etiquetas VALUES (?,?)", (contacto_id, et_id))
            conn.commit()
            audit_log(uid, 'CREATE', 'contactos', contacto_id, f'Nuevo contacto: {nombre}')

            # Enviar correo de bienvenida al contacto si tiene email
            email_contacto = request.form.get('email', '').strip()
            apellido_contacto = request.form.get('apellido', '').strip()
            nombre_completo = f"{nombre} {apellido_contacto}".strip()

            if email_contacto:
                agregado_por = session.get('nombre', 'Un usuario de AgendaPro')
                correo_ok = send_contact_email(email_contacto, nombre, apellido_contacto, agregado_por)
                if correo_ok:
                    session['swal'] = {
                        'icon': 'success',
                        'title': '¡Contacto agregado!',
                        'html': f'<b>{nombre_completo}</b> fue guardado correctamente.<br><small>📧 Se envió un correo de bienvenida a <b>{email_contacto}</b></small>',
                    }
                else:
                    session['swal'] = {
                        'icon': 'warning',
                        'title': 'Contacto agregado',
                        'html': f'<b>{nombre_completo}</b> fue guardado.<br><small>⚠️ No se pudo enviar el correo a <b>{email_contacto}</b></small>',
                    }
            else:
                session['swal'] = {
                    'icon': 'success',
                    'title': '¡Contacto agregado!',
                    'html': f'<b>{nombre_completo}</b> fue guardado correctamente en tu agenda.',
                }

            return redirect(url_for('listar_contactos'))

    return render_template('form_contacto.html', categorias=categorias, etiquetas=etiquetas, contacto=None)

@app.route('/contactos/editar/<int:cid>', methods=['GET', 'POST'])
@login_required
def editar_contacto(cid):
    uid = session['user_id']
    with get_db() as conn:
        contacto = conn.execute("SELECT * FROM contactos WHERE id=? AND usuario_id=? AND eliminado=0", (cid, uid)).fetchone()
        if not contacto:
            flash('Contacto no encontrado.', 'danger')
            return redirect(url_for('listar_contactos'))
        categorias    = conn.execute("SELECT * FROM categorias WHERE es_predefinida=1 ORDER BY nombre").fetchall()
        etiquetas     = conn.execute("SELECT * FROM etiquetas WHERE usuario_id=?", (uid,)).fetchall()
        cats_contacto = [r['categoria_id'] for r in conn.execute("SELECT categoria_id FROM contacto_categorias WHERE contacto_id=?", (cid,)).fetchall()]
        ets_contacto  = [r['etiqueta_id']  for r in conn.execute("SELECT etiqueta_id  FROM contacto_etiquetas  WHERE contacto_id=?", (cid,)).fetchall()]

    if request.method == 'POST':
        nombre = request.form.get('nombre', '').strip()
        if not nombre:
            flash('El nombre es obligatorio.', 'danger')
            return render_template('form_contacto.html', contacto=contacto, categorias=categorias,
                                   etiquetas=etiquetas, cats_contacto=cats_contacto, ets_contacto=ets_contacto)

        imagen_path = contacto['imagen_path']
        if 'imagen' in request.files:
            file = request.files['imagen']
            if file and file.filename and allowed_file(file.filename):
                filename = secure_filename(f"{uid}_{datetime.now().strftime('%Y%m%d%H%M%S')}_{file.filename}")
                file.save(os.path.join(UPLOAD_FOLDER, filename))
                imagen_path = filename

        with get_db() as conn:
            conn.execute(
                """UPDATE contactos SET nombre=?, apellido=?, email=?, telefono=?, telefono_alt=?,
                   empresa=?, cargo=?, direccion=?, ciudad=?, notas=?, imagen_path=?,
                   favorito=?, fecha_cumpleanos=?, fecha_modificacion=CURRENT_TIMESTAMP WHERE id=?""",
                (nombre, request.form.get('apellido'), request.form.get('email'),
                 request.form.get('telefono'), request.form.get('telefono_alt'),
                 request.form.get('empresa'), request.form.get('cargo'),
                 request.form.get('direccion'), request.form.get('ciudad'),
                 request.form.get('notas'), imagen_path,
                 1 if request.form.get('favorito') else 0,
                 request.form.get('fecha_cumpleanos') or None, cid)
            )
            conn.execute("DELETE FROM contacto_categorias WHERE contacto_id=?", (cid,))
            for cat_id in request.form.getlist('categorias'):
                conn.execute("INSERT OR IGNORE INTO contacto_categorias VALUES (?,?)", (cid, cat_id))
            conn.execute("DELETE FROM contacto_etiquetas WHERE contacto_id=?", (cid,))
            for et_id in request.form.getlist('etiquetas'):
                conn.execute("INSERT OR IGNORE INTO contacto_etiquetas VALUES (?,?)", (cid, et_id))
            conn.commit()
            audit_log(uid, 'UPDATE', 'contactos', cid, f'Contacto editado: {nombre}')
            flash('Contacto actualizado.', 'success')
            return redirect(url_for('listar_contactos'))

    return render_template('form_contacto.html', contacto=contacto, categorias=categorias,
                           etiquetas=etiquetas, cats_contacto=cats_contacto, ets_contacto=ets_contacto)

@app.route('/contactos/eliminar/<int:cid>', methods=['POST'])
@login_required
def eliminar_contacto(cid):
    uid = session['user_id']
    with get_db() as conn:
        conn.execute("UPDATE contactos SET eliminado=1, fecha_eliminacion=CURRENT_TIMESTAMP WHERE id=? AND usuario_id=?", (cid, uid))
        conn.commit()
        audit_log(uid, 'DELETE', 'contactos', cid, 'Enviado a papelera')
    flash('Contacto enviado a la papelera.', 'warning')
    return redirect(url_for('listar_contactos'))

@app.route('/contactos/papelera')
@login_required
def papelera():
    uid = session['user_id']
    with get_db() as conn:
        contactos = conn.execute("SELECT * FROM contactos WHERE usuario_id=? AND eliminado=1 ORDER BY fecha_eliminacion DESC", (uid,)).fetchall()
    return render_template('papelera.html', contactos=contactos)

@app.route('/contactos/restaurar/<int:cid>', methods=['POST'])
@login_required
def restaurar_contacto(cid):
    uid = session['user_id']
    with get_db() as conn:
        conn.execute("UPDATE contactos SET eliminado=0, fecha_eliminacion=NULL WHERE id=? AND usuario_id=?", (cid, uid))
        conn.commit()
        audit_log(uid, 'RESTORE', 'contactos', cid)
    flash('Contacto restaurado.', 'success')
    return redirect(url_for('papelera'))

@app.route('/contactos/eliminar-permanente/<int:cid>', methods=['POST'])
@login_required
def eliminar_permanente(cid):
    uid = session['user_id']
    with get_db() as conn:
        conn.execute("DELETE FROM contactos WHERE id=? AND usuario_id=?", (cid, uid))
        conn.commit()
        audit_log(uid, 'DELETE_PERMANENT', 'contactos', cid)
    flash('Contacto eliminado permanentemente.', 'danger')
    return redirect(url_for('papelera'))

@app.route('/contactos/toggle-favorito/<int:cid>', methods=['POST'])
@login_required
def toggle_favorito(cid):
    uid = session['user_id']
    with get_db() as conn:
        conn.execute("UPDATE contactos SET favorito = CASE WHEN favorito=1 THEN 0 ELSE 1 END WHERE id=? AND usuario_id=?", (cid, uid))
        conn.commit()
    return jsonify({'ok': True})


@app.route('/contactos/<int:cid>/enviar-correo', methods=['POST'])
@login_required
def enviar_correo_contacto(cid):
    uid = session['user_id']
    with get_db() as conn:
        contacto = conn.execute(
            "SELECT * FROM contactos WHERE id=? AND usuario_id=? AND eliminado=0", (cid, uid)
        ).fetchone()
    if not contacto:
        flash('Contacto no encontrado.', 'danger')
        return redirect(url_for('listar_contactos'))

    asunto  = request.form.get('asunto', '').strip()
    cuerpo  = request.form.get('cuerpo', '').strip()
    archivo = request.files.get('archivo')

    if not asunto or not cuerpo:
        flash('El asunto y el cuerpo del mensaje son obligatorios.', 'danger')
        return redirect(url_for('listar_contactos'))
    if not contacto['email']:
        flash('Este contacto no tiene email registrado.', 'warning')
        return redirect(url_for('listar_contactos'))

    nombre_remitente = session.get('nombre', 'Un usuario')
    if session.get('rol') == 'administrador':
        firma = 'el Administrador de AgendaPro'
    else:
        firma = f'{nombre_remitente} de AgendaPro'

    nombre_contacto = f"{contacto['nombre']} {contacto['apellido'] or ''}".strip()
    tiene_adjunto = 1 if (archivo and archivo.filename) else 0
    nombre_adjunto = secure_filename(archivo.filename) if tiene_adjunto else None

    msg_id = send_custom_email(
        destinatario=contacto['email'],
        nombre_contacto=nombre_contacto,
        asunto=asunto,
        cuerpo=cuerpo,
        firma_remitente=firma,
        nombre_remitente=nombre_remitente,
        archivo=archivo if tiene_adjunto else None,
    )
    ok = bool(msg_id)

    # Guardar registro del correo enviado
    with get_db() as conn:
        conn.execute(
            """INSERT INTO correos_enviados
               (remitente_id, destinatario_email, destinatario_nombre, contacto_id,
                asunto, cuerpo, tiene_adjunto, nombre_adjunto, enviado_ok, message_id)
               VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (uid, contacto['email'], nombre_contacto, cid,
             asunto, cuerpo, tiene_adjunto, nombre_adjunto, 1 if ok else 0,
             msg_id if ok else None)
        )
        conn.commit()

    if ok:
        audit_log(uid, 'EMAIL', 'contactos', cid, f'Correo enviado a {contacto["email"]}')
        flash(f'✅ Correo enviado exitosamente a {contacto["email"]}.', 'success')
    else:
        flash('❌ No se pudo enviar el correo. Verifica la configuración SMTP.', 'danger')
    return redirect(url_for('listar_contactos'))


@app.route('/correos-enviados')
@login_required
def correos_enviados():
    uid = session['user_id']
    rol = session.get('rol', '')
    with get_db() as conn:
        if rol == 'administrador':
            correos = conn.execute(
                """SELECT ce.*, u.nombre_completo as remitente_nombre, u.username as remitente_user
                   FROM correos_enviados ce
                   JOIN usuarios u ON ce.remitente_id = u.id
                   WHERE ce.eliminado=0
                   ORDER BY ce.fecha DESC"""
            ).fetchall()
        else:
            correos = conn.execute(
                """SELECT ce.*, u.nombre_completo as remitente_nombre, u.username as remitente_user
                   FROM correos_enviados ce
                   JOIN usuarios u ON ce.remitente_id = u.id
                   WHERE ce.remitente_id=? AND ce.eliminado=0
                   ORDER BY ce.fecha DESC""",
                (uid,)
            ).fetchall()
        recibidos_rows = conn.execute(
            "SELECT * FROM correos_recibidos WHERE usuario_id=? AND eliminado=0 ORDER BY fecha ASC",
            (uid,)
        ).fetchall()
        recibidos_map = {}
        for r in recibidos_rows:
            recibidos_map.setdefault(r['correo_enviado_id'], []).append(r)
        total       = len(correos)
        enviados_ok = sum(1 for c in correos if c['enviado_ok'])
        con_adjunto = sum(1 for c in correos if c['tiene_adjunto'])
        sin_leer    = sum(1 for r in recibidos_rows if not r['leido'])
        contactos   = conn.execute(
            "SELECT id, nombre, apellido, email FROM contactos WHERE usuario_id=? AND eliminado=0 AND email IS NOT NULL AND email != '' ORDER BY nombre",
            (uid,)
        ).fetchall()
    return render_template('correos_enviados.html',
        correos=correos, total=total,
        enviados_ok=enviados_ok, con_adjunto=con_adjunto,
        es_admin=(rol == 'administrador'),
        recibidos_map=recibidos_map, sin_leer=sin_leer,
        contactos=contactos)


@app.route('/correos/sincronizar-ajax', methods=['POST'])
@login_required
def sincronizar_correos_ajax():
    found = poll_inbox() or 0
    return jsonify(ok=True, found=found)


@app.route('/correos/sincronizar', methods=['POST'])
@login_required
def sincronizar_correos():
    poll_inbox()
    flash('📬 Buzón sincronizado.', 'success')
    return redirect(url_for('correos_enviados'))


@app.route('/correos/eliminar/<int:cid>', methods=['POST'])
@login_required
def eliminar_correo_enviado(cid):
    uid = session['user_id']
    with get_db() as conn:
        conn.execute(
            "UPDATE correos_enviados SET eliminado=1, fecha_eliminacion=CURRENT_TIMESTAMP WHERE id=? AND remitente_id=?",
            (cid, uid)
        )
        conn.commit()
    return jsonify(ok=True)


@app.route('/correos/recibidos/eliminar/<int:rid>', methods=['POST'])
@login_required
def eliminar_correo_recibido(rid):
    uid = session['user_id']
    with get_db() as conn:
        conn.execute(
            "UPDATE correos_recibidos SET eliminado=1, fecha_eliminacion=CURRENT_TIMESTAMP WHERE id=? AND usuario_id=?",
            (rid, uid)
        )
        conn.commit()
    return jsonify(ok=True)


@app.route('/correos/papelera')
@login_required
def papelera_correos():
    uid = session['user_id']
    rol = session.get('rol', '')
    with get_db() as conn:
        if rol == 'administrador':
            enviados = conn.execute(
                """SELECT ce.*, u.nombre_completo as remitente_nombre
                   FROM correos_enviados ce JOIN usuarios u ON ce.remitente_id=u.id
                   WHERE ce.eliminado=1 ORDER BY ce.fecha_eliminacion DESC"""
            ).fetchall()
        else:
            enviados = conn.execute(
                """SELECT ce.*, u.nombre_completo as remitente_nombre
                   FROM correos_enviados ce JOIN usuarios u ON ce.remitente_id=u.id
                   WHERE ce.remitente_id=? AND ce.eliminado=1
                   ORDER BY ce.fecha_eliminacion DESC""", (uid,)
            ).fetchall()
        recibidos = conn.execute(
            "SELECT * FROM correos_recibidos WHERE usuario_id=? AND eliminado=1 ORDER BY fecha_eliminacion DESC",
            (uid,)
        ).fetchall()
    return render_template('papelera_correos.html',
        enviados=enviados, recibidos=recibidos, es_admin=(rol == 'administrador'))


@app.route('/correos/restaurar-enviado/<int:cid>', methods=['POST'])
@login_required
def restaurar_correo_enviado(cid):
    uid = session['user_id']
    with get_db() as conn:
        conn.execute(
            "UPDATE correos_enviados SET eliminado=0, fecha_eliminacion=NULL WHERE id=? AND remitente_id=?",
            (cid, uid)
        )
        conn.commit()
    flash('✅ Correo restaurado.', 'success')
    return redirect(url_for('papelera_correos'))


@app.route('/correos/restaurar-recibido/<int:rid>', methods=['POST'])
@login_required
def restaurar_correo_recibido(rid):
    uid = session['user_id']
    with get_db() as conn:
        conn.execute(
            "UPDATE correos_recibidos SET eliminado=0, fecha_eliminacion=NULL WHERE id=? AND usuario_id=?",
            (rid, uid)
        )
        conn.commit()
    flash('✅ Respuesta restaurada.', 'success')
    return redirect(url_for('papelera_correos'))


@app.route('/correos/eliminar-definitivo-enviado/<int:cid>', methods=['POST'])
@login_required
def borrar_definitivo_enviado(cid):
    uid = session['user_id']
    with get_db() as conn:
        conn.execute("DELETE FROM correos_enviados WHERE id=? AND remitente_id=?", (cid, uid))
        conn.commit()
    flash('🗑️ Correo eliminado definitivamente.', 'success')
    return redirect(url_for('papelera_correos'))


@app.route('/correos/eliminar-definitivo-recibido/<int:rid>', methods=['POST'])
@login_required
def borrar_definitivo_recibido(rid):
    uid = session['user_id']
    with get_db() as conn:
        conn.execute("DELETE FROM correos_recibidos WHERE id=? AND usuario_id=?", (rid, uid))
        conn.commit()
    flash('🗑️ Respuesta eliminada definitivamente.', 'success')
    return redirect(url_for('papelera_correos'))


@app.route('/correo/responder', methods=['POST'])
@login_required
def responder_correo():
    uid         = session['user_id']
    rol         = session.get('rol', '')
    nombre      = session.get('nombre', '')
    dest_email  = request.form.get('destinatario_email', '').strip()
    dest_nombre = request.form.get('destinatario_nombre', '').strip()
    asunto      = request.form.get('asunto', '').strip()
    cuerpo      = request.form.get('cuerpo', '').strip()
    contacto_id = request.form.get('contacto_id', type=int)
    archivo     = request.files.get('archivo')

    if not dest_email or not asunto or not cuerpo:
        flash('Completa todos los campos.', 'warning')
        return redirect(url_for('correos_enviados'))

    firma = 'el Administrador de AgendaPro' if rol == 'administrador' else f'{nombre} de AgendaPro'

    archivo_tuple  = None
    nombre_adjunto = None
    if archivo and archivo.filename:
        nombre_adjunto = secure_filename(archivo.filename)
        archivo_tuple  = (archivo.read(), nombre_adjunto)

    msg_id = send_custom_email(dest_email, dest_nombre or dest_email, asunto, cuerpo, firma, nombre,
                               archivo=archivo_tuple)
    ok = bool(msg_id)

    with get_db() as conn:
        conn.execute(
            """INSERT INTO correos_enviados
               (remitente_id, destinatario_email, destinatario_nombre, contacto_id,
                asunto, cuerpo, tiene_adjunto, nombre_adjunto, enviado_ok, message_id)
               VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (uid, dest_email, dest_nombre or None, contacto_id,
             asunto, cuerpo, 1 if nombre_adjunto else 0, nombre_adjunto, 1 if ok else 0,
             msg_id if ok else None)
        )
        conn.commit()

    audit_log(uid, 'REPLY_EMAIL', 'correos_enviados')
    if ok:
        flash(f'✅ Respuesta enviada a {dest_email}.', 'success')
    else:
        flash('❌ No se pudo enviar la respuesta. Verifica la configuración SMTP.', 'danger')
    return redirect(url_for('correos_enviados'))


# ============================================================
# MENSAJERÍA INTERNA
# ============================================================

def _ensure_mensajes_table():
    with get_db() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS mensajes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            remitente_id INTEGER NOT NULL,
            destinatario_id INTEGER NOT NULL,
            asunto TEXT NOT NULL,
            cuerpo TEXT NOT NULL,
            leido INTEGER DEFAULT 0,
            hilo_id INTEGER,
            fecha DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (remitente_id) REFERENCES usuarios(id),
            FOREIGN KEY (destinatario_id) REFERENCES usuarios(id)
        )""")
        conn.commit()

_ensure_mensajes_table()


def _migrate_db():
    """Aplica migraciones incrementales al esquema existente."""
    with get_db() as conn:
        ce_cols = [r[1] for r in conn.execute("PRAGMA table_info(correos_enviados)").fetchall()]
        if 'message_id' not in ce_cols:
            conn.execute("ALTER TABLE correos_enviados ADD COLUMN message_id TEXT")
        if 'eliminado' not in ce_cols:
            conn.execute("ALTER TABLE correos_enviados ADD COLUMN eliminado INTEGER DEFAULT 0")
        if 'fecha_eliminacion' not in ce_cols:
            conn.execute("ALTER TABLE correos_enviados ADD COLUMN fecha_eliminacion DATETIME")

        conn.execute("""CREATE TABLE IF NOT EXISTS correos_recibidos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            usuario_id INTEGER NOT NULL,
            remitente_email TEXT NOT NULL,
            remitente_nombre TEXT,
            correo_enviado_id INTEGER,
            asunto TEXT,
            cuerpo TEXT NOT NULL,
            leido INTEGER DEFAULT 0,
            eliminado INTEGER DEFAULT 0,
            fecha_eliminacion DATETIME,
            message_id TEXT UNIQUE,
            fecha DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (usuario_id) REFERENCES usuarios(id),
            FOREIGN KEY (correo_enviado_id) REFERENCES correos_enviados(id)
        )""")
        # Add eliminado to correos_recibidos if it already existed without it
        cr_cols = [r[1] for r in conn.execute("PRAGMA table_info(correos_recibidos)").fetchall()]
        if 'eliminado' not in cr_cols:
            conn.execute("ALTER TABLE correos_recibidos ADD COLUMN eliminado INTEGER DEFAULT 0")
        if 'fecha_eliminacion' not in cr_cols:
            conn.execute("ALTER TABLE correos_recibidos ADD COLUMN fecha_eliminacion DATETIME")
        conn.commit()

_migrate_db()


# ── IMAP helpers ──────────────────────────────────────────────

def _decode_mime_str(s):
    parts = _decode_header(s or '')
    out = []
    for b, enc in parts:
        if isinstance(b, bytes):
            out.append(b.decode(enc or 'utf-8', errors='replace'))
        else:
            out.append(b)
    return ''.join(out)


def _strip_quoted_reply(text):
    """Elimina el texto citado (bloque "> On ... wrote:") de respuestas de Gmail/Outlook."""
    patterns = [
        r'\r?\nOn .{10,80}wrote:\r?\n',       # Gmail en inglés
        r'\r?\nEl .{10,80}escribi[oó]:\r?\n',  # Gmail en español
        r'\r?\n-{4,} ?Original Message ?-{4,}',# Outlook
        r'\r?\nDe:.*\nEnviado:',               # Outlook en español
        r'\r?\n_{10,}',                         # Línea guiones bajos
    ]
    for pat in patterns:
        m = re.search(pat, text, flags=re.IGNORECASE | re.DOTALL)
        if m:
            text = text[:m.start()].strip()
            break
    return text.strip()


def _extract_body(msg):
    """Extrae texto plano del mensaje MIME."""
    body = ''
    def _safe_decode(payload_bytes, charset):
        for enc in [charset or 'utf-8', 'utf-8', 'latin-1', 'cp1252']:
            try:
                return payload_bytes.decode(enc)
            except (UnicodeDecodeError, LookupError):
                continue
        return payload_bytes.decode('utf-8', errors='replace')

    if msg.is_multipart():
        for part in msg.walk():
            ct = part.get_content_type()
            cd = part.get('Content-Disposition', '')
            if ct == 'text/plain' and 'attachment' not in cd:
                body = _safe_decode(part.get_payload(decode=True) or b'', part.get_content_charset())
                break
        if not body:
            for part in msg.walk():
                ct = part.get_content_type()
                cd = part.get('Content-Disposition', '')
                if ct == 'text/html' and 'attachment' not in cd:
                    raw = _safe_decode(part.get_payload(decode=True) or b'', part.get_content_charset())
                    body = re.sub(r'<[^>]+>', '', raw).strip()
                    break
    else:
        body = _safe_decode(msg.get_payload(decode=True) or b'', msg.get_content_charset())
    return body.strip()


def _normalize_subject(s):
    return re.sub(r'^(Re|RE|Fwd|FW|RV|Res)(\[\d+\])?:\s*', '', s or '',
                  flags=re.IGNORECASE).strip().lower()


def poll_inbox():
    """Consulta el buzón de Gmail vía IMAP y guarda las respuestas a correos de AgendaPro."""
    if not EMAIL_ENABLED:
        return
    try:
        with get_db() as conn:
            sent_rows = conn.execute(
                "SELECT id, remitente_id, message_id, destinatario_email, asunto FROM correos_enviados WHERE enviado_ok=1"
            ).fetchall()
            if not sent_rows:
                return

            # Mapa primario: message_id → sent_row
            sent_map_mid = {r['message_id']: r for r in sent_rows if r['message_id']}

            # Mapa fallback: (email_lower, asunto_normalizado) → sent_row
            sent_map_subj = {}
            for r in sent_rows:
                key = (r['destinatario_email'].lower(), _normalize_subject(r['asunto']))
                sent_map_subj.setdefault(key, []).append(r)

            existing_ids = {r[0] for r in conn.execute(
                "SELECT message_id FROM correos_recibidos WHERE message_id IS NOT NULL"
            ).fetchall()}

        mail = imaplib.IMAP4_SSL('imap.gmail.com', 993)
        mail.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
        mail.select('INBOX')

        since = (datetime.now() - timedelta(days=90)).strftime('%d-%b-%Y')
        status, data = mail.search(None, f'SINCE {since}')
        if status != 'OK' or not data[0]:
            mail.logout()
            return

        found = 0
        for num in data[0].split():
            # Solo headers primero — rápido
            status, hdr_data = mail.fetch(
                num,
                '(BODY.PEEK[HEADER.FIELDS (MESSAGE-ID IN-REPLY-TO REFERENCES FROM SUBJECT)])'
            )
            if status != 'OK':
                continue
            hdr_raw = hdr_data[0][1] if hdr_data[0] else b''
            hdr_msg = _email_lib.message_from_bytes(hdr_raw)

            incoming_mid = (hdr_msg.get('Message-ID') or '').strip()
            if incoming_mid in existing_ids:
                continue

            in_reply_to = (hdr_msg.get('In-Reply-To') or '').strip()
            references  = (hdr_msg.get('References')  or '').strip()
            from_raw    = hdr_msg.get('From', '')
            m_email     = re.search(r'[\w.+\-]+@[\w.\-]+', from_raw)
            from_email  = m_email.group(0).lower() if m_email else ''
            subject_raw = _decode_mime_str(hdr_msg.get('Subject', ''))

            # ① Match primario: In-Reply-To / References contra nuestros message_id
            sent_row = sent_map_mid.get(in_reply_to)
            if not sent_row:
                for ref in references.split():
                    sent_row = sent_map_mid.get(ref.strip())
                    if sent_row:
                        break

            # ② Fallback: asunto normalizado + email del destinatario
            if not sent_row and from_email:
                key = (from_email, _normalize_subject(subject_raw))
                candidates = sent_map_subj.get(key, [])
                if candidates:
                    sent_row = candidates[-1]  # más reciente enviado a esa persona

            if not sent_row:
                continue  # No es una respuesta a AgendaPro

            # Descargar mensaje completo para el cuerpo
            status, raw = mail.fetch(num, '(RFC822)')
            if status != 'OK':
                continue
            msg = _email_lib.message_from_bytes(raw[0][1])

            from_name  = _decode_mime_str(from_raw.split('<')[0].strip().strip('"'))
            subject    = _decode_mime_str(msg.get('Subject', '(sin asunto)'))
            body_full  = _extract_body(msg)
            body       = _strip_quoted_reply(body_full)  # solo el texto nuevo
            fecha_raw  = msg.get('Date', '')
            try:
                from email.utils import parsedate_to_datetime
                fecha_dt = parsedate_to_datetime(fecha_raw).strftime('%Y-%m-%d %H:%M:%S')
            except Exception:
                fecha_dt = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

            with get_db() as conn:
                try:
                    conn.execute(
                        """INSERT INTO correos_recibidos
                           (usuario_id, remitente_email, remitente_nombre,
                            correo_enviado_id, asunto, cuerpo, message_id, fecha)
                           VALUES (?,?,?,?,?,?,?,?)""",
                        (sent_row['remitente_id'], from_email, from_name or None,
                         sent_row['id'], subject, body or body_full,
                         incoming_mid or None, fecha_dt)
                    )
                    conn.commit()
                    existing_ids.add(incoming_mid)
                    found += 1
                except Exception:
                    pass

        mail.logout()
        print(f'[IMAP] {found} nueva(s) — {datetime.now().strftime("%H:%M:%S")}', flush=True)
        return found
    except Exception as e:
        print(f'[IMAP ERROR] {e}', flush=True)
        return 0


def _start_imap_poller():
    # En modo debug de Flask, solo arrancar en el proceso hijo (WERKZEUG_RUN_MAIN=true)
    # En producción (sin reloader) siempre arrancar
    if os.environ.get('WERKZEUG_RUN_MAIN') != 'true' and os.environ.get('WERKZEUG_RUN_MAIN') is not None:
        return  # Es el proceso reloader — no arrancar hilo duplicado

    def loop():
        time.sleep(6)
        while True:
            try:
                poll_inbox()
            except Exception:
                pass
            time.sleep(60)

    t = threading.Thread(target=loop, daemon=True, name='imap-poller')
    t.start()

_start_imap_poller()


@app.route('/mensajes')
@login_required
def mensajes():
    uid = session['user_id']
    tab = request.args.get('tab', 'recibidos')
    with get_db() as conn:
        if tab == 'enviados':
            msgs = conn.execute("""
                SELECT m.*, u.nombre_completo AS otro_nombre, u.username AS otro_user
                FROM mensajes m
                JOIN usuarios u ON m.destinatario_id = u.id
                WHERE m.remitente_id = ?
                ORDER BY m.fecha DESC
            """, (uid,)).fetchall()
        else:
            msgs = conn.execute("""
                SELECT m.*, u.nombre_completo AS otro_nombre, u.username AS otro_user
                FROM mensajes m
                JOIN usuarios u ON m.remitente_id = u.id
                WHERE m.destinatario_id = ?
                ORDER BY m.fecha DESC
            """, (uid,)).fetchall()
        no_leidos = conn.execute(
            "SELECT COUNT(*) FROM mensajes WHERE destinatario_id=? AND leido=0", (uid,)
        ).fetchone()[0]
        usuarios = conn.execute(
            "SELECT id, nombre_completo, username FROM usuarios WHERE id!=? AND activo=1 ORDER BY nombre_completo",
            (uid,)
        ).fetchall()
    return render_template('mensajes.html',
        msgs=msgs, tab=tab, no_leidos=no_leidos,
        usuarios=usuarios, hilo=None)


@app.route('/mensajes/enviar', methods=['POST'])
@login_required
def enviar_mensaje_interno():
    uid = session['user_id']
    dest_id = request.form.get('destinatario_id', type=int)
    asunto  = request.form.get('asunto', '').strip()
    cuerpo  = request.form.get('cuerpo', '').strip()
    if not dest_id or not asunto or not cuerpo:
        flash('Completa todos los campos del mensaje.', 'warning')
        return redirect(url_for('mensajes'))
    with get_db() as conn:
        if not conn.execute("SELECT id FROM usuarios WHERE id=? AND activo=1", (dest_id,)).fetchone():
            flash('Usuario destinatario no encontrado.', 'danger')
            return redirect(url_for('mensajes'))
        cur = conn.execute(
            "INSERT INTO mensajes (remitente_id, destinatario_id, asunto, cuerpo) VALUES (?,?,?,?)",
            (uid, dest_id, asunto, cuerpo)
        )
        msg_id = cur.lastrowid
        conn.execute("UPDATE mensajes SET hilo_id=? WHERE id=?", (msg_id, msg_id))
        conn.commit()
    audit_log(uid, 'SEND_MSG', 'mensajes', msg_id)
    flash('✉️ Mensaje enviado correctamente.', 'success')
    return redirect(url_for('ver_hilo', mid=msg_id))


@app.route('/mensajes/<int:mid>')
@login_required
def ver_hilo(mid):
    uid = session['user_id']
    with get_db() as conn:
        root = conn.execute("SELECT * FROM mensajes WHERE id=?", (mid,)).fetchone()
        if not root:
            flash('Mensaje no encontrado.', 'danger')
            return redirect(url_for('mensajes'))
        hilo_id = root['hilo_id'] or mid
        hilo = conn.execute("""
            SELECT m.*,
                   r.nombre_completo AS remitente_nombre, r.username AS remitente_user,
                   d.nombre_completo AS destinatario_nombre, d.username AS destinatario_user
            FROM mensajes m
            JOIN usuarios r ON m.remitente_id = r.id
            JOIN usuarios d ON m.destinatario_id = d.id
            WHERE m.hilo_id = ? AND (m.remitente_id=? OR m.destinatario_id=?)
            ORDER BY m.fecha ASC
        """, (hilo_id, uid, uid)).fetchall()
        if not hilo:
            flash('No tienes acceso a este mensaje.', 'danger')
            return redirect(url_for('mensajes'))
        conn.execute(
            "UPDATE mensajes SET leido=1 WHERE hilo_id=? AND destinatario_id=? AND leido=0",
            (hilo_id, uid)
        )
        conn.commit()
        last = hilo[-1]
        reply_to_id     = last['destinatario_id']    if last['remitente_id'] == uid else last['remitente_id']
        reply_to_nombre = last['destinatario_nombre'] if last['remitente_id'] == uid else last['remitente_nombre']
        no_leidos = conn.execute(
            "SELECT COUNT(*) FROM mensajes WHERE destinatario_id=? AND leido=0", (uid,)
        ).fetchone()[0]
    return render_template('mensajes.html',
        hilo=hilo, hilo_id=hilo_id, msgs=None, tab=None,
        reply_to_id=reply_to_id, reply_to_nombre=reply_to_nombre,
        no_leidos=no_leidos, usuarios=[])


@app.route('/mensajes/<int:mid>/responder', methods=['POST'])
@login_required
def responder_mensaje(mid):
    uid    = session['user_id']
    cuerpo  = request.form.get('cuerpo', '').strip()
    dest_id = request.form.get('destinatario_id', type=int)
    hilo_id = request.form.get('hilo_id', type=int)
    if not cuerpo:
        flash('Escribe algo antes de responder.', 'warning')
        return redirect(url_for('ver_hilo', mid=mid))
    with get_db() as conn:
        root = conn.execute("SELECT asunto FROM mensajes WHERE id=?", (hilo_id,)).fetchone()
        asunto = ('Re: ' + root['asunto']) if root else 'Re: Mensaje'
        conn.execute(
            "INSERT INTO mensajes (remitente_id, destinatario_id, asunto, cuerpo, hilo_id) VALUES (?,?,?,?,?)",
            (uid, dest_id, asunto, cuerpo, hilo_id)
        )
        conn.commit()
    audit_log(uid, 'REPLY_MSG', 'mensajes', hilo_id)
    return redirect(url_for('ver_hilo', mid=hilo_id))


@app.route('/api/mensajes/no-leidos')
@login_required
def api_no_leidos():
    uid = session['user_id']
    with get_db() as conn:
        count = conn.execute(
            "SELECT COUNT(*) FROM mensajes WHERE destinatario_id=? AND leido=0", (uid,)
        ).fetchone()[0]
    return jsonify(count=count)


# ============================================================
# EXPORTAR CSV
# ============================================================
@app.route('/contactos/exportar-csv')
@login_required
def exportar_csv():
    uid = session['user_id']
    with get_db() as conn:
        contactos = conn.execute(
            "SELECT nombre, apellido, email, telefono, telefono_alt, empresa, cargo, direccion, ciudad, notas FROM contactos WHERE usuario_id=? AND eliminado=0 ORDER BY nombre",
            (uid,)
        ).fetchall()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['Nombre', 'Apellido', 'Email', 'Teléfono', 'Tel. Alt', 'Empresa', 'Cargo', 'Dirección', 'Ciudad', 'Notas'])
    for c in contactos:
        writer.writerow(list(c))

    output.seek(0)
    audit_log(uid, 'EXPORT_CSV', 'contactos')
    return send_file(
        io.BytesIO(output.getvalue().encode('utf-8-sig')),
        mimetype='text/csv',
        as_attachment=True,
        download_name=f'contactos_{datetime.now().strftime("%Y%m%d")}.csv'
    )

# ============================================================
# CATEGORÍAS
# ============================================================
@app.route('/categorias')
@login_required
def gestionar_categorias():
    with get_db() as conn:
        categorias = conn.execute(
            """SELECT cat.*, COUNT(cc.contacto_id) as total_contactos
               FROM categorias cat
               LEFT JOIN contacto_categorias cc ON cat.id=cc.categoria_id
               LEFT JOIN contactos c ON cc.contacto_id=c.id AND c.eliminado=0
               WHERE cat.es_predefinida=1
               GROUP BY cat.id ORDER BY cat.nombre"""
        ).fetchall()
    return render_template('categorias.html', categorias=categorias)

@app.route('/categorias/crear', methods=['POST'])
@admin_required
def crear_categoria():
    uid = session['user_id']
    nombre = request.form.get('nombre', '').strip()
    color  = request.form.get('color', '#4A90D9')
    icono  = request.form.get('icono', '📁')
    if not nombre:
        flash('El nombre es obligatorio.', 'danger')
        return redirect(url_for('gestionar_categorias'))
    with get_db() as conn:
        conn.execute("INSERT INTO categorias (nombre, color, icono, es_predefinida, usuario_id) VALUES (?,?,?,1,NULL)",
                     (nombre, color, icono))
        conn.commit()
        audit_log(uid, 'CREATE', 'categorias', detalle=f'Nueva categoría global: {nombre}')
    flash(f'Categoría "{nombre}" creada y visible para todos los usuarios.', 'success')
    return redirect(url_for('gestionar_categorias'))

@app.route('/categorias/editar/<int:cid>', methods=['POST'])
@admin_required
def editar_categoria(cid):
    uid = session['user_id']
    nombre = request.form.get('nombre', '').strip()
    color  = request.form.get('color', '#4A90D9')
    icono  = request.form.get('icono', '📁')
    with get_db() as conn:
        conn.execute("UPDATE categorias SET nombre=?, color=?, icono=? WHERE id=?",
                     (nombre, color, icono, cid))
        conn.commit()
        audit_log(uid, 'UPDATE', 'categorias', cid)
    flash('Categoría actualizada.', 'success')
    return redirect(url_for('gestionar_categorias'))

@app.route('/categorias/eliminar/<int:cid>', methods=['POST'])
@admin_required
def eliminar_categoria(cid):
    uid = session['user_id']
    with get_db() as conn:
        cat = conn.execute("SELECT * FROM categorias WHERE id=?", (cid,)).fetchone()
        if cat:
            conn.execute("DELETE FROM categorias WHERE id=?", (cid,))
            conn.commit()
            audit_log(uid, 'DELETE', 'categorias', cid)
            flash('Categoría eliminada.', 'warning')
    return redirect(url_for('gestionar_categorias'))

# ============================================================
# USUARIOS (Mantenimiento)
# ============================================================
@app.route('/usuarios')
@admin_required
def gestionar_usuarios():
    with get_db() as conn:
        usuarios = conn.execute(
            "SELECT u.*, r.nombre as rol_nombre FROM usuarios u JOIN roles r ON u.rol_id=r.id ORDER BY u.nombre_completo"
        ).fetchall()
        roles = conn.execute("SELECT * FROM roles").fetchall()
    return render_template('usuarios.html', usuarios=usuarios, roles=roles)

@app.route('/usuarios/editar/<int:uid_target>', methods=['POST'])
@admin_required
def editar_usuario(uid_target):
    nombre = request.form.get('nombre_completo', '').strip()
    email  = request.form.get('email', '').strip()
    rol_id = request.form.get('rol_id')
    activo = 1 if request.form.get('activo') else 0
    with get_db() as conn:
        conn.execute("UPDATE usuarios SET nombre_completo=?, email=?, rol_id=?, activo=?, fecha_modificacion=CURRENT_TIMESTAMP WHERE id=?",
                     (nombre, email, rol_id, activo, uid_target))
        conn.commit()
        audit_log(session['user_id'], 'UPDATE', 'usuarios', uid_target, 'Editado por admin')
    flash('Usuario actualizado.', 'success')
    return redirect(url_for('gestionar_usuarios'))

@app.route('/usuarios/cambiar-password', methods=['POST'])
@login_required
def cambiar_password():
    uid    = session['user_id']
    actual = request.form.get('password_actual', '')
    nueva  = request.form.get('password_nueva', '')
    confirm = request.form.get('password_confirm', '')

    with get_db() as conn:
        user = conn.execute("SELECT * FROM usuarios WHERE id=?", (uid,)).fetchone()
        if not check_password_hash(user['password_hash'], actual):
            flash('Contraseña actual incorrecta.', 'danger')
            return redirect(url_for('perfil'))
        if nueva != confirm:
            flash('Las contraseñas nuevas no coinciden.', 'danger')
            return redirect(url_for('perfil'))
        pw_errors = validate_password(nueva)
        if pw_errors:
            flash(' | '.join(pw_errors), 'danger')
            return redirect(url_for('perfil'))

        h = generate_password_hash(nueva)
        conn.execute("UPDATE usuarios SET password_hash=? WHERE id=?", (h, uid))
        conn.commit()
        audit_log(uid, 'PASSWORD_CHANGE', 'usuarios', uid)
        flash('Contraseña actualizada correctamente.', 'success')

    return redirect(url_for('perfil'))

@app.route('/perfil')
@login_required
def perfil():
    uid = session['user_id']
    with get_db() as conn:
        user     = conn.execute("SELECT u.*, r.nombre as rol_nombre FROM usuarios u JOIN roles r ON u.rol_id=r.id WHERE u.id=?", (uid,)).fetchone()
        preguntas = conn.execute("SELECT * FROM preguntas_secretas").fetchall()
    return render_template('perfil.html', user=user, preguntas=preguntas)

# ============================================================
# BITÁCORA
# ============================================================
@app.route('/bitacora')
@admin_required
def bitacora():
    filtro_accion  = request.args.get('accion', '')
    filtro_usuario = request.args.get('usuario', '')
    filtro_fecha   = request.args.get('fecha', '')

    with get_db() as conn:
        # Build filtered query
        where = ["1=1"]
        params = []
        if filtro_accion:
            where.append("b.accion = ?"); params.append(filtro_accion)
        if filtro_usuario:
            where.append("(u.username LIKE ? OR u.nombre_completo LIKE ?)")
            params += [f'%{filtro_usuario}%', f'%{filtro_usuario}%']
        if filtro_fecha:
            where.append("DATE(b.fecha) = ?"); params.append(filtro_fecha)

        registros = conn.execute(
            f"""SELECT b.*, u.username, u.nombre_completo FROM bitacora_auditoria b
               LEFT JOIN usuarios u ON b.usuario_id=u.id
               WHERE {' AND '.join(where)}
               ORDER BY b.fecha DESC LIMIT 300""", params
        ).fetchall()

        # Stats for cards
        stats_accion = conn.execute(
            "SELECT accion, COUNT(*) as cnt FROM bitacora_auditoria GROUP BY accion ORDER BY cnt DESC"
        ).fetchall()
        total_hoy = conn.execute(
            "SELECT COUNT(*) FROM bitacora_auditoria WHERE DATE(fecha)=DATE('now')"
        ).fetchone()[0]
        logins_hoy = conn.execute(
            "SELECT COUNT(*) FROM bitacora_auditoria WHERE accion='LOGIN' AND DATE(fecha)=DATE('now')"
        ).fetchone()[0]

        # Activity last 14 days for line chart
        por_dia = conn.execute(
            """SELECT DATE(fecha) as dia, COUNT(*) as cnt
               FROM bitacora_auditoria
               WHERE fecha >= DATE('now','-13 days')
               GROUP BY dia ORDER BY dia"""
        ).fetchall()

        # Top users
        top_usuarios = conn.execute(
            """SELECT u.nombre_completo, u.username, COUNT(b.id) as cnt
               FROM bitacora_auditoria b
               LEFT JOIN usuarios u ON b.usuario_id=u.id
               GROUP BY b.usuario_id ORDER BY cnt DESC LIMIT 8"""
        ).fetchall()

        # All unique actions for filter dropdown
        acciones_unicas = conn.execute(
            "SELECT DISTINCT accion FROM bitacora_auditoria ORDER BY accion"
        ).fetchall()

    return render_template('bitacora.html',
        registros=registros,
        stats_accion=stats_accion,
        total_hoy=total_hoy,
        logins_hoy=logins_hoy,
        por_dia=por_dia,
        top_usuarios=top_usuarios,
        acciones_unicas=acciones_unicas,
        filtro_accion=filtro_accion,
        filtro_usuario=filtro_usuario,
        filtro_fecha=filtro_fecha,
        total_registros=len(registros),
    )

# ============================================================
# ACERCA DE
# ============================================================
@app.route('/acerca-de')
@login_required
def acerca_de():
    return render_template('acerca_de.html')


@app.route('/acerca-de/enviar', methods=['POST'])
@login_required
def enviar_caratula():
    destinatario = request.form.get('email_destino', '').strip()
    if not destinatario:
        flash('Debes ingresar un correo destinatario.', 'danger')
        return redirect(url_for('acerca_de'))

    ok = send_caratula_email(destinatario)
    if ok:
        flash(f'✅ Carátula enviada exitosamente a {destinatario}.', 'success')
    else:
        flash(f'❌ No se pudo enviar a {destinatario}. Verifica que el correo sea válido.', 'danger')
    return redirect(url_for('acerca_de'))


def send_custom_email(destinatario, nombre_contacto, asunto, cuerpo, firma_remitente, nombre_remitente, archivo=None):
    """Envía un correo personalizado desde un usuario a un contacto."""
    if not EMAIL_ENABLED or not destinatario:
        return False
    try:
        from email.mime.base import MIMEBase
        from email import encoders as email_encoders

        msg_id = f'<agenda-{uuid.uuid4().hex}@agendapro>'
        msg = MIMEMultipart('mixed')
        msg['Subject']    = asunto
        msg['From']       = f'AgendaPro <{EMAIL_ADDRESS}>'
        msg['To']         = destinatario
        msg['Message-ID'] = msg_id

        cuerpo_html = cuerpo.replace('\n', '<br>')
        html = f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="UTF-8">
<style>
*{{margin:0;padding:0;box-sizing:border-box}}
body{{font-family:'Segoe UI',Arial,sans-serif;background:#f0f4ff;padding:24px 10px}}
.wrap{{max-width:560px;margin:auto;border-radius:20px;overflow:hidden;box-shadow:0 8px 40px rgba(59,91,219,.18)}}
.hdr{{background:linear-gradient(135deg,#0f172a 0%,#1e3a5f 50%,#3b5bdb 100%);padding:40px 32px 32px;text-align:center;position:relative;overflow:hidden}}
.hdr-blob1{{position:absolute;width:200px;height:200px;border-radius:50%;background:rgba(124,58,237,.35);top:-60px;right:-40px;filter:blur(40px)}}
.hdr-blob2{{position:absolute;width:150px;height:150px;border-radius:50%;background:rgba(12,166,120,.3);bottom:-40px;left:-30px;filter:blur(35px)}}
.hdr-logo{{font-size:3rem;position:relative;z-index:1;display:block;margin-bottom:.5rem}}
.hdr h1{{color:#fff;font-size:1.5rem;font-weight:800;position:relative;z-index:1;margin-bottom:.3rem}}
.hdr p{{color:rgba(255,255,255,.72);font-size:.88rem;position:relative;z-index:1}}
.sender-bar{{background:rgba(255,255,255,.12);border:1px solid rgba(255,255,255,.2);border-radius:12px;padding:12px 20px;margin-top:20px;position:relative;z-index:1;display:inline-block}}
.sender-bar span{{color:rgba(255,255,255,.9);font-size:.85rem;font-weight:600}}
.body{{background:#fff;padding:36px 32px}}
.greeting{{font-size:1.15rem;font-weight:700;color:#1a1f36;margin-bottom:.75rem}}
.msg-box{{background:#f8faff;border-left:4px solid #3b5bdb;border-radius:0 12px 12px 0;padding:20px 22px;margin:20px 0;color:#2d3561;font-size:.95rem;line-height:1.7}}
.footer-card{{background:linear-gradient(135deg,#0f172a,#1e3a5f);border-radius:16px;padding:24px 28px;margin-top:28px;text-align:center}}
.footer-card .fc-logo{{font-size:2rem;margin-bottom:.5rem}}
.footer-card h3{{color:#fff;font-size:1rem;font-weight:700;margin-bottom:.4rem}}
.footer-meta{{display:flex;flex-direction:column;gap:.3rem;margin-top:12px}}
.footer-meta span{{font-size:.78rem;color:rgba(255,255,255,.7);padding:.25rem .75rem;background:rgba(255,255,255,.08);border-radius:20px;display:inline-block}}
.bottom{{background:#f0f4ff;padding:16px;text-align:center;font-size:.72rem;color:#8892aa}}
</style></head>
<body>
<div class="wrap">
  <div class="hdr">
    <div class="hdr-blob1"></div><div class="hdr-blob2"></div>
    <span class="hdr-logo">📇</span>
    <h1>AgendaPro</h1>
    <p>Sistema de Agenda de Contactos</p>
    <div class="sender-bar">
      <span>📨 Este correo te lo ha mandado <strong>{firma_remitente}</strong></span>
    </div>
  </div>
  <div class="body">
    <p class="greeting">Hola, {nombre_contacto}!</p>
    <p style="color:#4a5578;font-size:.9rem;margin-bottom:.5rem">Has recibido un mensaje a través de <strong>AgendaPro</strong>:</p>
    <div class="msg-box">{cuerpo_html}</div>
    <div class="footer-card">
      <div class="fc-logo">🎓</div>
      <h3>AgendaPro — Proyecto Académico</h3>
      <div class="footer-meta">
        <span>📚 Sistemas Operativos II</span>
        <span>👨‍🏫 Ing. MA. Erick Alvarez</span>
        <span>👤 Desarrollado por Jose Alberto Cayetano Fuentes</span>
      </div>
    </div>
  </div>
  <div class="bottom">Universidad Mariano Gálvez de Guatemala &nbsp;·&nbsp; AgendaPro v1.0.0</div>
</div>
</body></html>"""

        alt = MIMEMultipart('alternative')
        alt.attach(MIMEText(f"Hola {nombre_contacto},\n\nEste correo te lo ha mandado {firma_remitente}.\n\n{cuerpo}\n\n— AgendaPro\nDesarrollado por Jose Alberto Cayetano Fuentes\nSistemas Operativos II · Ing. MA. Erick Alvarez", 'plain', 'utf-8'))
        alt.attach(MIMEText(html, 'html', 'utf-8'))
        msg.attach(alt)

        if archivo and archivo.filename:
            part = MIMEBase('application', 'octet-stream')
            part.set_payload(archivo.read())
            email_encoders.encode_base64(part)
            safe_name = secure_filename(archivo.filename)
            part.add_header('Content-Disposition', f'attachment; filename="{safe_name}"')
            msg.attach(part)

        with smtplib.SMTP(EMAIL_HOST, EMAIL_PORT, timeout=15) as srv:
            srv.ehlo(); srv.starttls(); srv.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
            srv.sendmail(EMAIL_ADDRESS, destinatario, msg.as_string())
        return msg_id   # truthy string — callers can use as bool or store it
    except Exception as e:
        print(f'[CUSTOM EMAIL ERROR] {e}')
        return False


def send_caratula_email(destinatario):
    """Envía la carátula del proyecto como correo HTML elegante."""
    if not EMAIL_ENABLED:
        return False
    try:
        msg = MIMEMultipart('alternative')
        msg['Subject'] = '📇 AgendaPro — Carátula del Proyecto'
        msg['From']    = f'AgendaPro <{EMAIL_ADDRESS}>'
        msg['To']      = destinatario

        texto_plano = """
AgendaPro — Carátula del Proyecto
==================================
Sistema de Agenda de Contactos

Universidad Mariano Gálvez de Guatemala
Facultad de Ingeniería en Sistemas

Curso:        Sistemas Operativos II
Catedrático:  Ing. MA. Erick Alvarez
Estudiante:   Jose Alberto Cayetano Fuentes
Versión:      1.0.0
Año:          2026

TECNOLOGÍAS
-----------
Backend:     Python 3 + Flask
Base datos:  SQLite3 (Normalizada 3FN)
Frontend:    HTML5 + CSS3 + JavaScript (Responsive)
Seguridad:   PBKDF2-SHA256, Bloqueo temporal, Sesiones
S.O.:        Manjaro Linux & Kubuntu

MÓDULOS
-------
✅ Seguridad y Autenticación completa
✅ Gestión de Contactos (Agregar, Listar, Buscar, Editar, Eliminar)
✅ Gestión de Categorías con color e ícono
✅ Mantenimiento de Usuarios con roles
✅ Base de Datos normalizada hasta 3FN
✅ Diseño Responsive
✅ Exportación CSV, Bitácora de Auditoría, Papelera
✅ Dashboard, Modo Oscuro, Favoritos, Calendario de Cumpleaños
        """

        texto_html = f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
  * {{ margin:0; padding:0; box-sizing:border-box; }}
  body {{ font-family:'Segoe UI',Arial,sans-serif; background:#f0f4ff; padding:30px 10px; color:#1a1f36; }}
  .wrap {{ max-width:580px; margin:auto; border-radius:20px; overflow:hidden; box-shadow:0 12px 50px rgba(59,91,219,.2); }}

  /* ── HEADER ── */
  .hdr {{ background:linear-gradient(135deg,#3b5bdb 0%,#7c3aed 100%);
          padding:50px 30px 45px; text-align:center; position:relative; overflow:hidden; }}
  .hdr::before {{ content:''; position:absolute; top:-60px; right:-60px;
                  width:220px; height:220px; border-radius:50%; background:rgba(255,255,255,.07); }}
  .hdr::after  {{ content:''; position:absolute; bottom:-70px; left:-40px;
                  width:200px; height:200px; border-radius:50%; background:rgba(255,255,255,.05); }}
  .hdr-logo {{ font-size:4rem; position:relative; z-index:1; display:block; margin-bottom:10px; }}
  .hdr-title {{ color:#fff; font-size:2rem; font-weight:700; position:relative; z-index:1; letter-spacing:-.02em; }}
  .hdr-sub   {{ color:rgba(255,255,255,.78); font-size:.95rem; margin-top:6px; position:relative; z-index:1; }}
  .hdr-badge {{ display:inline-block; margin-top:16px; background:rgba(255,255,255,.18);
                border:1px solid rgba(255,255,255,.35); color:#fff;
                padding:.35rem 1.1rem; border-radius:999px; font-size:.82rem; font-weight:600;
                position:relative; z-index:1; }}

  /* ── INSTITUCIÓN ── */
  .inst {{ background:#fff; padding:22px 28px; display:flex; align-items:center; gap:16px;
           border-bottom:1px solid #e8edf8; }}
  .inst-icon {{ font-size:2.2rem; flex-shrink:0; }}
  .inst-name {{ font-size:1rem; font-weight:700; color:#3b5bdb; }}
  .inst-fac  {{ font-size:.83rem; color:#8892aa; margin-top:2px; }}

  /* ── DATOS GRID ── */
  .datos {{ background:#fff; padding:28px; display:grid; grid-template-columns:1fr 1fr; gap:14px; }}
  .dato {{ background:#f8faff; border:1px solid #e8edf8; border-radius:10px; padding:14px 16px; }}
  .dato-label {{ font-size:.72rem; font-weight:700; color:#8892aa; text-transform:uppercase;
                 letter-spacing:.06em; margin-bottom:5px; }}
  .dato-value {{ font-size:.92rem; font-weight:600; color:#1a1f36; }}

  /* ── TECNOLOGÍAS ── */
  .section {{ background:#fff; padding:24px 28px; border-top:1px solid #e8edf8; }}
  .section-title {{ font-size:.8rem; font-weight:700; color:#8892aa; text-transform:uppercase;
                    letter-spacing:.08em; margin-bottom:14px; padding-left:10px;
                    border-left:3px solid #3b5bdb; }}
  .tech-grid {{ display:grid; grid-template-columns:repeat(3,1fr); gap:10px; }}
  .tech-item {{ background:#f8faff; border:1px solid #e8edf8; border-radius:8px;
                padding:12px 10px; text-align:center; }}
  .tech-icon  {{ font-size:1.6rem; display:block; margin-bottom:5px; }}
  .tech-name  {{ font-size:.75rem; font-weight:700; color:#1a1f36; }}
  .tech-desc  {{ font-size:.68rem; color:#8892aa; margin-top:2px; }}

  /* ── MÓDULOS ── */
  .modulos {{ background:#fff; padding:0 28px 24px; border-top:1px solid #e8edf8; }}
  .modulo-item {{ display:flex; align-items:flex-start; gap:10px; padding:8px 0;
                  border-bottom:1px solid #f0f4ff; font-size:.85rem; }}
  .modulo-item:last-child {{ border-bottom:none; }}
  .mod-check {{ color:#2f9e44; font-weight:700; flex-shrink:0; margin-top:1px; }}
  .mod-text  {{ color:#4a5578; line-height:1.5; }}
  .mod-text strong {{ color:#1a1f36; }}

  /* ── 3FN ── */
  .fn-section {{ background:#eef1ff; padding:22px 28px; }}
  .fn-row {{ display:flex; gap:12px; margin-bottom:10px; align-items:flex-start; }}
  .fn-row:last-child {{ margin-bottom:0; }}
  .fn-badge {{ background:#3b5bdb; color:#fff; padding:.2rem .7rem;
               border-radius:999px; font-size:.75rem; font-weight:700; flex-shrink:0; }}
  .fn-text  {{ font-size:.82rem; color:#4a5578; line-height:1.5; }}

  /* ── FOOTER ── */
  .ftr {{ background:linear-gradient(135deg,#1e2535,#252d42); padding:28px; text-align:center; }}
  .ftr-brand {{ color:#fff; font-size:1.1rem; font-weight:700; margin-bottom:6px; }}
  .ftr-info  {{ color:#6272a4; font-size:.78rem; line-height:1.8; }}
  .ftr-year  {{ color:#4c6ef5; font-size:.75rem; margin-top:10px; }}
</style>
</head>
<body>
<div class="wrap">

  <!-- HEADER -->
  <div class="hdr">
    <span class="hdr-logo">📇</span>
    <div class="hdr-title">AgendaPro</div>
    <div class="hdr-sub">Sistema de Agenda de Contactos</div>
    <span class="hdr-badge">Versión 1.0.0</span>
  </div>

  <!-- INSTITUCIÓN -->
  <div class="inst">
    <div class="inst-icon">🎓</div>
    <div>
      <div class="inst-name">Universidad Mariano Gálvez de Guatemala</div>
      <div class="inst-fac">Facultad de Ingeniería en Sistemas de Información</div>
    </div>
  </div>

  <!-- DATOS DEL PROYECTO -->
  <div class="datos">
    <div class="dato">
      <div class="dato-label">📚 Curso</div>
      <div class="dato-value">Sistemas Operativos II</div>
    </div>
    <div class="dato">
      <div class="dato-label">👨‍🏫 Catedrático</div>
      <div class="dato-value">Ing. MA. Erick Alvarez</div>
    </div>
    <div class="dato" style="grid-column:span 2">
      <div class="dato-label">👤 Estudiante</div>
      <div class="dato-value">Jose Alberto Cayetano Fuentes</div>
    </div>
    <div class="dato">
      <div class="dato-label">📅 Año</div>
      <div class="dato-value">2026</div>
    </div>
    <div class="dato">
      <div class="dato-label">📤 Enviado</div>
      <div class="dato-value">{datetime.now().strftime('%d/%m/%Y %H:%M')}</div>
    </div>
  </div>

  <!-- TECNOLOGÍAS -->
  <div class="section">
    <div class="section-title">🛠️ Tecnologías utilizadas</div>
    <div class="tech-grid">
      <div class="tech-item"><span class="tech-icon">🐍</span><div class="tech-name">Python 3 + Flask</div><div class="tech-desc">Backend web</div></div>
      <div class="tech-item"><span class="tech-icon">🗄️</span><div class="tech-name">SQLite3</div><div class="tech-desc">Base de datos 3FN</div></div>
      <div class="tech-item"><span class="tech-icon">🎨</span><div class="tech-name">HTML5+CSS3+JS</div><div class="tech-desc">Frontend responsive</div></div>
      <div class="tech-item"><span class="tech-icon">🔐</span><div class="tech-name">PBKDF2-SHA256</div><div class="tech-desc">Encriptación</div></div>
      <div class="tech-item"><span class="tech-icon">🖥️</span><div class="tech-name">Manjaro Linux</div><div class="tech-desc">S.O. primario</div></div>
      <div class="tech-item"><span class="tech-icon">🐧</span><div class="tech-name">Kubuntu</div><div class="tech-desc">S.O. secundario</div></div>
    </div>
  </div>

  <!-- MÓDULOS -->
  <div class="section modulos">
    <div class="section-title" style="margin-bottom:10px">✅ Módulos implementados</div>
    <div class="modulo-item"><span class="mod-check">✅</span><div class="mod-text"><strong>Seguridad y Autenticación:</strong> Login, registro, recuperación, bloqueo temporal, encriptación, ver/ocultar contraseña.</div></div>
    <div class="modulo-item"><span class="mod-check">✅</span><div class="mod-text"><strong>Gestión de Contactos:</strong> Agregar (con foto), listar, buscar, filtrar por categoría, editar, eliminar, favoritos.</div></div>
    <div class="modulo-item"><span class="mod-check">✅</span><div class="mod-text"><strong>Gestión de Categorías:</strong> Crear, editar, eliminar, color e ícono, categorías predefinidas y personalizadas.</div></div>
    <div class="modulo-item"><span class="mod-check">✅</span><div class="mod-text"><strong>Mantenimiento de Usuarios:</strong> Editar, cambiar contraseña, activar/desactivar, roles Admin/Usuario.</div></div>
    <div class="modulo-item"><span class="mod-check">✅</span><div class="mod-text"><strong>Extra técnicas:</strong> Exportación CSV, bitácora de auditoría, papelera de reciclaje, detección de duplicados.</div></div>
    <div class="modulo-item"><span class="mod-check">✅</span><div class="mod-text"><strong>Extra visuales:</strong> Dashboard con estadísticas, modo oscuro, favoritos, calendario de cumpleaños, diseño responsive.</div></div>
  </div>

  <!-- 3FN -->
  <div class="fn-section">
    <div class="section-title" style="border-left-color:#7c3aed">🗃️ Normalización — Base de Datos 3FN</div>
    <div class="fn-row"><span class="fn-badge">1FN</span><span class="fn-text">Todos los atributos son atómicos, sin grupos repetitivos. Cada celda contiene un único valor.</span></div>
    <div class="fn-row"><span class="fn-badge">2FN</span><span class="fn-text">Todo atributo no clave depende completamente de la clave primaria. La tabla <em>contacto_categorias</em> elimina dependencias parciales.</span></div>
    <div class="fn-row"><span class="fn-badge">3FN</span><span class="fn-text">Sin dependencias transitivas. <em>rol_id</em> referencia la tabla <em>roles</em> en lugar de repetir el nombre del rol en cada usuario.</span></div>
  </div>

  <!-- FOOTER -->
  <div class="ftr">
    <div class="ftr-brand">📇 AgendaPro</div>
    <div class="ftr-info">
      Universidad Mariano Gálvez de Guatemala<br>
      Sistemas Operativos II · Ing. MA. Erick Alvarez<br>
      Jose Alberto Cayetano Fuentes
    </div>
    <div class="ftr-year">© 2026 — Todos los derechos reservados</div>
  </div>

</div>
</body>
</html>"""

        msg.attach(MIMEText(texto_plano, 'plain', 'utf-8'))
        msg.attach(MIMEText(texto_html,  'html',  'utf-8'))

        context = ssl.create_default_context()
        with smtplib.SMTP(EMAIL_HOST, EMAIL_PORT, timeout=15) as servidor:
            servidor.ehlo()
            servidor.starttls(context=context)
            servidor.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
            servidor.sendmail(EMAIL_ADDRESS, destinatario, msg.as_string())

        print(f"[EMAIL] Carátula enviada a {destinatario}")
        return True

    except smtplib.SMTPRecipientsRefused:
        print(f"[EMAIL ERROR] Destinatario rechazado: {destinatario}")
        return False
    except Exception as e:
        print(f"[EMAIL ERROR] {type(e).__name__}: {e}")
        return False

# ============================================================
# API para detección de duplicados
# ============================================================
@app.route('/api/verificar-duplicado')
@login_required
def verificar_duplicado():
    uid     = session['user_id']
    nombre  = request.args.get('nombre', '')
    telefono = request.args.get('telefono', '')
    with get_db() as conn:
        dup = conn.execute(
            "SELECT id, nombre, apellido, telefono FROM contactos WHERE usuario_id=? AND eliminado=0 AND (nombre LIKE ? OR telefono=?)",
            (uid, f'%{nombre}%', telefono)
        ).fetchone()
    if dup:
        return jsonify({'duplicado': True, 'contacto': dict(dup)})
    return jsonify({'duplicado': False})

# ============================================================
# INICIO
# ============================================================
if __name__ == '__main__':
    init_db()
    print("=" * 60)
    print("  AGENDA DE CONTACTOS - Iniciando servidor...")
    print("  URL: http://localhost:5000")
    print("  Usuario admin: admin / Admin123!")
    print("  Correos: EMAIL_ENABLED =", EMAIL_ENABLED)
    print("=" * 60)
    app.run(debug=True, host='0.0.0.0', port=5000)
    

    