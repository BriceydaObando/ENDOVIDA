
import os


def obtener_conexion():
    """
    Conecta ENDOVIDA con Neon PostgreSQL.
    Si no hay configuración de PostgreSQL, utiliza SQL Server local.
    """

    database_url = os.environ.get("DATABASE_URL", "").strip()

    # Compatibilidad con conexión mediante DATABASE_URL.
    database_url = database_url.strip('"').strip("'")

    if database_url.startswith("DATABASE_URL="):
        database_url = database_url.split("=", 1)[1].strip()
        database_url = database_url.strip('"').strip("'")

    # Detectar conexión PostgreSQL mediante URL o variables PG.
    usa_postgresql = bool(
        database_url or os.environ.get("PGHOST", "").strip()
    )

    if usa_postgresql:
        import psycopg

        if database_url and not os.environ.get("PGHOST", "").strip():
            return psycopg.connect(
              database_url,
              sslmode="require",
              channel_binding="require"
    )

        # Obtener las variables de conexión de Neon.
        host = os.environ.get("PGHOST", "").strip()
        database = os.environ.get("PGDATABASE", "").strip()
        usuario = os.environ.get("PGUSER", "").strip()
        contrasena = os.environ.get("PGPASSWORD", "")
        puerto = os.environ.get("PGPORT", "5432").strip()

        # Comprobar que no falte ningún dato.
        if not all([host, database, usuario, contrasena, puerto]):
            raise RuntimeError(
                "Faltan variables de conexión de Neon en el archivo .env."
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

    usa_postgresql = bool(
        os.environ.get("DATABASE_URL", "").strip()
        or os.environ.get("PGHOST", "").strip()
    )

    if usa_postgresql:
        consulta = consulta.replace("?", "%s")

    if parametros is None:
        cursor.execute(consulta)
    else:
        cursor.execute(consulta, parametros)
