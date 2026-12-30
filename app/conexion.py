
import os


def obtener_conexion():
    """
    Conecta ENDOVIDA con Neon PostgreSQL.
    Si no hay configuración de PostgreSQL, utiliza SQL Server local.
    """

    database_url = os.environ.get("DATABASE_URL", "").strip()

    # Limpiar comillas exteriores.
    database_url = database_url.strip('"').strip("'")

    # Compatibilidad con una variable que incluya DATABASE_URL=.
    if database_url.startswith("DATABASE_URL="):
        database_url = database_url.split("=", 1)[1].strip()
        database_url = database_url.strip('"').strip("'")

    # Conexión mediante la dirección completa de Neon.
    if database_url:

        import psycopg

        # La dirección de Neon ya incluye los parámetros SSL.
        # No agregarlos nuevamente como argumentos separados.
        return psycopg.connect(database_url)

    # Conexión mediante variables individuales de PostgreSQL.
    host = os.environ.get("PGHOST", "").strip()

    if host:

        import psycopg

        database = os.environ.get("PGDATABASE", "").strip()
        usuario = os.environ.get("PGUSER", "").strip()
        contrasena = os.environ.get("PGPASSWORD", "")
        puerto = os.environ.get("PGPORT", "5432").strip()

        if not all([database, usuario, contrasena, puerto]):
            raise RuntimeError(
                "Faltan variables de conexión de Neon."
            )

        try:
            puerto = int(puerto)
        except ValueError:
            raise RuntimeError(
                "El puerto de conexión de Neon no es válido."
            )

        return psycopg.connect(
            host=host,
            dbname=database,
            user=usuario,
            password=contrasena,
            port=puerto,
            sslmode="require",
            channel_binding="require"
        )

    # Conexión local alternativa mediante SQL Server.
    import pyodbc

    conexion = pyodbc.connect(
        r"DRIVER={ODBC Driver 18 for SQL Server};"
        r"SERVER=(localdb)\MSSQLLocalDB;"
        r"DATABASE=EndoVida;"
        r"Trusted_Connection=yes;"
        r"TrustServerCertificate=yes;"
    )

    return conexion


def ejecutar_consulta(cursor, consulta, parametros=None):
    """
    Adapta los parámetros según el motor de base de datos.
    """

    database_url = os.environ.get("DATABASE_URL", "").strip()
    host = os.environ.get("PGHOST", "").strip()

    usa_postgresql = bool(database_url or host)

    if usa_postgresql:
        consulta = consulta.replace("?", "%s")

    if parametros is None:
        cursor.execute(consulta)
    else:
        cursor.execute(consulta, parametros)
