
import os

from app.conexion import obtener_conexion, ejecutar_consulta
from werkzeug.security import generate_password_hash


def obtener_pacientes():
    conexion = obtener_conexion()
    try:
        cursor = conexion.cursor()
        ejecutar_consulta(cursor, """
            SELECT id_paciente, nombre, apellido, documento,
                   edad, correo, telefono
            FROM PACIENTES
            ORDER BY id_paciente
        """)
        return cursor.fetchall()
    finally:
        conexion.close()


def registrar_paciente(nombre, apellido, documento, edad, correo, telefono):
    conexion = obtener_conexion()
    try:
        cursor = conexion.cursor()
        ejecutar_consulta(cursor, """
            INSERT INTO PACIENTES
            (nombre, apellido, documento, edad, correo, telefono)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (nombre, apellido, documento, edad, correo, telefono))
        conexion.commit()
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()


def registrar_usuario_con_paciente(
    usuario,
    contrasena,
    nombre,
    apellido,
    documento,
    edad,
    correo,
    telefono
):
    """
    Crea una cuenta con rol usuario y su perfil de paciente.
    Ambas operaciones se confirman juntas o se cancelan juntas.
    """

    usuario = usuario.strip()
    nombre = nombre.strip()
    apellido = apellido.strip()
    documento = documento.strip()
    correo = correo.strip() or None
    telefono = telefono.strip() or None

    if not usuario or not contrasena:
        raise ValueError("El usuario y la contraseña son obligatorios.")

    if not nombre or not apellido or not documento:
        raise ValueError("Completa los datos personales obligatorios.")

    edad = int(edad)

    if edad <= 0:
        raise ValueError("La edad debe ser mayor que cero.")

    contrasena_protegida = generate_password_hash(contrasena)

    conexion = obtener_conexion()

    try:
        cursor = conexion.cursor()

        # Detectar la base de datos utilizada:
        # Neon PostgreSQL o SQL Server local.
        if os.environ.get("DATABASE_URL"):
            ejecutar_consulta(cursor, """
                INSERT INTO USUARIOS
                    (usuario, contrasena, rol)
                VALUES (?, ?, 'usuario')
                RETURNING id_usuario
            """, (usuario, contrasena_protegida))
        else:
            ejecutar_consulta(cursor, """
                INSERT INTO USUARIOS
                    (usuario, contrasena, rol)
                OUTPUT INSERTED.id_usuario
                VALUES (?, ?, 'usuario')
            """, (usuario, contrasena_protegida))

        resultado = cursor.fetchone()

        if not resultado:
            raise RuntimeError(
                "No se pudo obtener el identificador de la cuenta."
            )

        id_usuario = resultado[0]

        # Crear el perfil y relacionarlo con la cuenta.
        ejecutar_consulta(cursor, """
            INSERT INTO PACIENTES
                (nombre, apellido, documento, edad,
                 correo, telefono, id_usuario)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            nombre,
            apellido,
            documento,
            edad,
            correo,
            telefono,
            id_usuario
        ))

        conexion.commit()

        return id_usuario

    except Exception:
        conexion.rollback()
        raise

    finally:
        conexion.close()


def obtener_seguimientos():
    conexion = obtener_conexion()
    try:
        cursor = conexion.cursor()
        ejecutar_consulta(cursor, """
            SELECT s.id_seguimiento,
                   s.id_paciente,
                   s.id_personal,
                   s.fecha,
                   s.observaciones,
                   s.estado
            FROM SEGUIMIENTO s
            ORDER BY s.id_seguimiento
        """)
        return cursor.fetchall()
    finally:
        conexion.close()


def obtener_personal_salud():
    conexion = obtener_conexion()
    try:
        cursor = conexion.cursor()
        ejecutar_consulta(cursor, """
            SELECT id_personal, nombre, apellido
            FROM PERSONAL_SALUD
            ORDER BY nombre
        """)
        return cursor.fetchall()
    finally:
        conexion.close()


def registrar_seguimiento(
    id_paciente, id_personal, fecha, observacion, estado
):
    conexion = obtener_conexion()
    try:
        cursor = conexion.cursor()
        ejecutar_consulta(cursor, """
            INSERT INTO SEGUIMIENTO
            (id_paciente, id_personal, fecha, observaciones, estado)
            VALUES (?, ?, ?, ?, ?)
        """, (id_paciente, id_personal, fecha, observacion, estado))
        conexion.commit()
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()


def obtener_reportes():
    conexion = obtener_conexion()
    try:
        cursor = conexion.cursor()
        ejecutar_consulta(cursor, """
            SELECT r.id_reporte,
                   r.id_paciente,
                   r.fecha,
                   r.tiempo_reporte,
                   r.descripcion
            FROM REPORTE r
            ORDER BY r.id_reporte
        """)
        return cursor.fetchall()
    finally:
        conexion.close()


def registrar_reporte(id_paciente, fecha, tiempo_reporte, descripcion):
    conexion = obtener_conexion()
    try:
        cursor = conexion.cursor()
        ejecutar_consulta(cursor, """
            INSERT INTO REPORTE
            (id_paciente, fecha, tiempo_reporte, descripcion)
            VALUES (?, ?, ?, ?)
        """, (id_paciente, fecha, tiempo_reporte, descripcion))
        conexion.commit()
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()


def registrar_usuario(usuario, contrasena):
    conexion = obtener_conexion()
    try:
        cursor = conexion.cursor()
        contrasena_protegida = generate_password_hash(contrasena)
        ejecutar_consulta(cursor, """
            INSERT INTO USUARIOS (usuario, contrasena)
            VALUES (?, ?)
        """, (usuario, contrasena_protegida))
        conexion.commit()
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()


def eliminar_usuario(id_usuario):
    conexion = obtener_conexion()
    try:
        cursor = conexion.cursor()
        ejecutar_consulta(
            cursor,
            "DELETE FROM USUARIOS WHERE id_usuario = ?",
            (id_usuario,)
        )
        conexion.commit()
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()


def obtener_usuarios():
    conexion = obtener_conexion()
    try:
        cursor = conexion.cursor()
        ejecutar_consulta(cursor, """
            SELECT id_usuario, usuario, rol
            FROM USUARIOS
            ORDER BY id_usuario
        """)
        return cursor.fetchall()
    finally:
        conexion.close()


def existe_usuario(usuario):
    """Comprueba si ya existe una cuenta con ese nombre de usuario."""
    conexion = obtener_conexion()
    try:
        cursor = conexion.cursor()
        ejecutar_consulta(
            cursor,
            "SELECT id_usuario FROM USUARIOS WHERE usuario = ?",
            (usuario,)
        )
        return cursor.fetchone() is not None
    finally:
        conexion.close()


def obtener_paciente_usuario(id_usuario):
    """Obtiene exclusivamente el perfil asociado a una cuenta."""

    conexion = obtener_conexion()
    try:
        cursor = conexion.cursor()

        ejecutar_consulta(cursor, """
            SELECT id_paciente, nombre, apellido, documento,
                   edad, correo, telefono
            FROM PACIENTES
            WHERE id_usuario = ?
        """, (id_usuario,))

        return cursor.fetchone()

    finally:
        conexion.close()


def registrar_reporte_usuario(id_usuario, fecha, descripcion):
    """Registra un reporte para el paciente de la sesión."""

    conexion = obtener_conexion()

    try:
        cursor = conexion.cursor()

        ejecutar_consulta(cursor, """
            SELECT id_paciente
            FROM PACIENTES
            WHERE id_usuario = ?
        """, (id_usuario,))

        paciente = cursor.fetchone()

        if not paciente:
            raise ValueError(
                "No se encontró un perfil de paciente asociado a la cuenta."
            )

        id_paciente = paciente[0]

        ejecutar_consulta(cursor, """
            INSERT INTO REPORTE
                (id_paciente, fecha, descripcion)
            VALUES (?, ?, ?)
        """, (id_paciente, fecha, descripcion))

        conexion.commit()

    except Exception:
        conexion.rollback()
        raise

    finally:
        conexion.close()


def obtener_reportes_usuario(id_usuario):
    """Consulta únicamente los reportes del usuario autenticado."""

    conexion = obtener_conexion()

    try:
        cursor = conexion.cursor()

        ejecutar_consulta(cursor, """
            SELECT r.id_reporte,
                   r.fecha,
                   r.tiempo_reporte,
                   r.descripcion
            FROM REPORTE r
            INNER JOIN PACIENTES p
                ON r.id_paciente = p.id_paciente
            WHERE p.id_usuario = ?
            ORDER BY r.fecha DESC, r.id_reporte DESC
        """, (id_usuario,))

        return cursor.fetchall()

    finally:
        conexion.close()


def obtener_seguimientos_usuario(id_usuario):
    """Consulta únicamente los seguimientos del paciente autenticado."""

    conexion = obtener_conexion()

    try:
        cursor = conexion.cursor()

        ejecutar_consulta(cursor, """
            SELECT s.fecha,
                   s.observaciones,
                   s.estado
            FROM SEGUIMIENTO s
            INNER JOIN PACIENTES p
                ON s.id_paciente = p.id_paciente
            WHERE p.id_usuario = ?
            ORDER BY s.fecha DESC, s.id_seguimiento DESC
        """, (id_usuario,))

        return cursor.fetchall()

    finally:
        conexion.close()
