from datetime import date
from functools import wraps

from flask import (
    render_template,
    request,
    redirect,
    url_for,
    session,
    abort
)

from werkzeug.security import check_password_hash

from app import app
from app.conexion import obtener_conexion, ejecutar_consulta

from app.modelos import (
    obtener_pacientes,
    registrar_paciente,
    obtener_seguimientos,
    obtener_reportes,
    obtener_personal_salud,
    registrar_seguimiento,
    registrar_reporte,
    obtener_usuarios,
    existe_usuario,
    registrar_usuario_con_paciente,
    obtener_paciente_usuario,
    registrar_reporte_usuario,
    obtener_reportes_usuario,
    obtener_seguimientos_usuario
)


# ==========================================
# CONTROL DE ACCESO Y PERMISOS
# ==========================================

def rol_requerido(*roles_permitidos):

    def decorador(funcion):

        @wraps(funcion)
        def decorada(*args, **kwargs):

            if "id_usuario" not in session:
                return redirect(url_for("login"))

            if session.get("rol") not in roles_permitidos:
                abort(403)

            return funcion(*args, **kwargs)

        return decorada

    return decorador


# ==========================================
# PÁGINA PRINCIPAL
# ==========================================

@app.route("/")
def inicio():
    return render_template("inicio.html")


# ==========================================
# INICIAR SESIÓN
# ==========================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        usuario = request.form.get("usuario", "").strip()
        contrasena = request.form.get("contrasena", "")

        if not usuario or not contrasena:
            return render_template(
                "login.html",
                mensaje="Ingresa tu usuario y contraseña."
            )

        conexion = obtener_conexion()

        try:
            cursor = conexion.cursor()

            ejecutar_consulta(cursor, """
                SELECT id_usuario, usuario, contrasena, rol
                FROM USUARIOS
                WHERE usuario = ?
            """, (usuario,))

            usuario_encontrado = cursor.fetchone()

        finally:
            conexion.close()

        if not usuario_encontrado:
            return render_template(
                "login.html",
                mensaje="Usuario o contraseña incorrectos."
            )

        coincide = check_password_hash(
            usuario_encontrado[2],
            contrasena
        )

        if not coincide:
            return render_template(
                "login.html",
                mensaje="Usuario o contraseña incorrectos."
            )

        rol = usuario_encontrado[3]

        if rol not in ("usuario", "personal_salud"):
            return render_template(
                "login.html",
                mensaje="No se pudo validar el acceso a la cuenta."
            )

        session.clear()

        session["id_usuario"] = usuario_encontrado[0]
        session["usuario"] = usuario_encontrado[1]
        session["rol"] = rol

        if rol == "usuario":
            return redirect(url_for("mi_espacio"))

        return redirect(url_for("inicio"))

    mensaje = None

    if request.args.get("registrado") == "si":
        mensaje = (
            "Tu cuenta fue creada correctamente. "
            "Ya puedes iniciar sesión."
        )

    return render_template(
        "login.html",
        mensaje=mensaje
    )


# ==========================================
# CERRAR SESIÓN
# ==========================================

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# ==========================================
# REGISTRO PÚBLICO DE USUARIOS
# ==========================================

@app.route("/registro", methods=["GET", "POST"])
def registro():

    if "id_usuario" in session:

        if session.get("rol") == "usuario":
            return redirect(url_for("mi_espacio"))

        return redirect(url_for("inicio"))

    if request.method == "POST":

        nombre = request.form.get("nombre", "").strip()
        apellido = request.form.get("apellido", "").strip()
        documento = request.form.get("documento", "").strip()
        edad_texto = request.form.get("edad", "").strip()
        correo = request.form.get("correo", "").strip()
        telefono = request.form.get("telefono", "").strip()
        usuario = request.form.get("usuario", "").strip()
        contrasena = request.form.get("contrasena", "")

        if not all([
            nombre,
            apellido,
            documento,
            edad_texto,
            usuario,
            contrasena
        ]):
            return render_template(
                "registro.html",
                mensaje="Completa todos los campos obligatorios."
            )

        if len(usuario) < 3 or len(usuario) > 50:
            return render_template(
                "registro.html",
                mensaje="El usuario debe tener entre 3 y 50 caracteres."
            )

        if len(contrasena) < 8:
            return render_template(
                "registro.html",
                mensaje="La contraseña debe tener al menos 8 caracteres."
            )

        try:
            edad = int(edad_texto)

            if edad < 1 or edad > 120:
                raise ValueError

        except ValueError:
            return render_template(
                "registro.html",
                mensaje="Ingresa una edad válida."
            )

        if existe_usuario(usuario):
            return render_template(
                "registro.html",
                mensaje="Ese nombre de usuario ya está registrado. Elige otro."
            )

        try:
            registrar_usuario_con_paciente(
                usuario,
                contrasena,
                nombre,
                apellido,
                documento,
                edad,
                correo,
                telefono
            )

        except ValueError as error:
            return render_template(
                "registro.html",
                mensaje=str(error)
            )

        except Exception:
            return render_template(
                "registro.html",
                mensaje=(
                    "No fue posible completar el registro. "
                    "Verifica los datos e intenta nuevamente."
                )
            )

        return redirect(url_for("login", registrado="si"))

    return render_template("registro.html")


# ==========================================
# MÓDULO DE PACIENTES
# SOLO PERSONAL DE SALUD
# ==========================================

@app.route("/pacientes", methods=["GET", "POST"])
@rol_requerido("personal_salud")
def pacientes():

    if request.method == "POST":

        nombre = request.form["nombre"].strip()
        apellido = request.form["apellido"].strip()
        documento = request.form["documento"].strip()
        edad = request.form["edad"]
        correo = request.form["correo"].strip()
        telefono = request.form["telefono"].strip()

        registrar_paciente(
            nombre,
            apellido,
            documento,
            edad,
            correo,
            telefono
        )

    pacientes_registrados = obtener_pacientes()

    return render_template(
        "pacientes.html",
        pacientes=pacientes_registrados
    )


# ==========================================
# MÓDULO DE SEGUIMIENTO
# SOLO PERSONAL DE SALUD
# ==========================================

@app.route("/seguimiento", methods=["GET", "POST"])
@rol_requerido("personal_salud")
def seguimiento():

    mensaje = None

    if request.method == "POST":

        try:
            id_paciente = int(request.form["id_paciente"])
            id_personal = int(request.form["id_personal"])
            fecha = date.fromisoformat(request.form["fecha"])
            observaciones = request.form["observaciones"].strip()
            estado = request.form["estado"]

            if not observaciones:
                raise ValueError

            registrar_seguimiento(
                id_paciente,
                id_personal,
                fecha,
                observaciones,
                estado
            )

            mensaje = "Seguimiento registrado correctamente."

        except (ValueError, KeyError, TypeError):
            mensaje = (
                "Verifica los datos del formulario "
                "e intenta nuevamente."
            )

    pacientes_registrados = obtener_pacientes()
    personal = obtener_personal_salud()
    seguimientos = obtener_seguimientos()

    return render_template(
        "seguimiento.html",
        pacientes=pacientes_registrados,
        personal=personal,
        seguimientos=seguimientos,
        mensaje=mensaje
    )


# ==========================================
# REPORTES GENERALES
# SOLO PERSONAL DE SALUD
# ==========================================

@app.route("/reportes", methods=["GET", "POST"])
@rol_requerido("personal_salud")
def reportes():

    mensaje = None

    if request.method == "POST":

        try:
            id_paciente = int(request.form["id_paciente"])
            fecha = date.fromisoformat(request.form["fecha"])
            tiempo_reporte = request.form["tiempo_reporte"].strip()
            descripcion = request.form["descripcion"].strip()

            if not tiempo_reporte or len(tiempo_reporte) > 50:
                raise ValueError

            if not descripcion:
                raise ValueError

            registrar_reporte(
                id_paciente,
                fecha,
                tiempo_reporte,
                descripcion
            )

            mensaje = "Reporte registrado correctamente."

        except (ValueError, KeyError, TypeError):
            mensaje = (
                "Verifica los datos del formulario "
                "e intenta nuevamente."
            )

    pacientes_registrados = obtener_pacientes()
    reportes = obtener_reportes()

    return render_template(
        "reportes.html",
        pacientes=pacientes_registrados,
        reportes=reportes,
        mensaje=mensaje
    )


# ==========================================
# GESTIÓN DE USUARIOS
# SOLO PERSONAL DE SALUD
# ==========================================

@app.route("/usuarios", methods=["GET", "POST"])
@rol_requerido("personal_salud")
def usuarios():

    mensaje = None

    if request.method == "POST":
        mensaje = (
            "La eliminación directa de cuentas está deshabilitada "
            "para proteger los registros."
        )

    usuarios_registrados = obtener_usuarios()

    return render_template(
        "usuarios.html",
        usuarios=usuarios_registrados,
        mensaje=mensaje
    )


# ==========================================
# ESPACIO PERSONAL DEL USUARIO
# ==========================================

@app.route("/mi-espacio")
@rol_requerido("usuario")
def mi_espacio():

    id_usuario = session["id_usuario"]
    paciente = obtener_paciente_usuario(id_usuario)

    return render_template(
        "mi_espacio.html",
        paciente=paciente
    )


# ==========================================
# PERFIL PERSONAL
# ==========================================

@app.route("/mi-perfil")
@rol_requerido("usuario")
def mi_perfil():

    id_usuario = session["id_usuario"]
    paciente = obtener_paciente_usuario(id_usuario)

    return render_template(
        "mi_perfil.html",
        paciente=paciente
    )


# ==========================================
# REGISTRO Y CONSULTA DE SÍNTOMAS
# ==========================================

@app.route("/mis-reportes", methods=["GET", "POST"])
@rol_requerido("usuario")
def mis_reportes():

    id_usuario = session["id_usuario"]
    paciente = obtener_paciente_usuario(id_usuario)

    mensaje = None

    if not paciente:
        return render_template(
            "mis_reportes.html",
            paciente=None,
            reportes=[],
            mensaje="No encontramos un perfil asociado a tu cuenta."
        )

    if request.method == "POST":

        try:
            fecha = date.fromisoformat(
                request.form.get("fecha", "")
            )

            descripcion = request.form.get(
                "descripcion", ""
            ).strip()

            if not descripcion or len(descripcion) > 500:
                raise ValueError

            registrar_reporte_usuario(
                id_usuario,
                fecha,
                descripcion
            )

            return redirect(
                url_for("mis_reportes", registrado="si")
            )

        except (ValueError, TypeError):
            mensaje = (
                "Verifica la fecha y la descripción del reporte."
            )

        except Exception:
            mensaje = (
                "No fue posible guardar el reporte. "
                "Intenta nuevamente."
            )

    if request.args.get("registrado") == "si":
        mensaje = "Tu reporte se guardó correctamente."

    reportes_personales = obtener_reportes_usuario(id_usuario)

    return render_template(
        "mis_reportes.html",
        paciente=paciente,
        reportes=reportes_personales,
        mensaje=mensaje
    )


# ==========================================
# SEGUIMIENTO PERSONAL
# ==========================================

@app.route("/mi-seguimiento")
@rol_requerido("usuario")
def mi_seguimiento():

    id_usuario = session["id_usuario"]

    seguimientos_personales = obtener_seguimientos_usuario(
        id_usuario
    )

    return render_template(
        "mi_seguimiento.html",
        seguimientos=seguimientos_personales
    )