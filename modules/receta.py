from src.conexion import obtener_conexion
from datetime import date

def _guardar_pasos_e_ingredientes(cursor, id_receta, pasos, ingredientes):
    for paso in pasos:
        cursor.execute(
            "INSERT INTO Paso (id_receta, numero, descripcion_paso) VALUES (%s, %s, %s)",
            (id_receta, paso["numero"], paso["descripcion_paso"])
        )

    cursor.execute("SELECT nombre, id_ingrediente FROM Ingrediente")
    ingredientes_bd = cursor.fetchall()

    for ingrediente in ingredientes:
        nombre_ing = ingrediente["TEXTo_libre"]
        id_ingrediente = None

        for nombre, id_bd in ingredientes_bd:
            if nombre_ing.strip().lower() == nombre.strip().lower():
                id_ingrediente = id_bd
                break

        if id_ingrediente is None:
            cursor.execute(
                "INSERT INTO Ingrediente (nombre, oficial) VALUES (%s, %s)",
                (nombre_ing, False)
            )
            id_ingrediente = cursor.lastrowid
            ingredientes_bd.append((nombre_ing, id_ingrediente))

        cursor.execute(
            """INSERT INTO RecetaIngrediente
               (id_receta, id_ingrediente, cantidad, unidad, TEXTo_libre)
               VALUES (%s, %s, %s, %s, %s)""",
            (id_receta, id_ingrediente, ingrediente["cantidad"],
             ingrediente["unidad"], ingrediente["TEXTo_libre"])
        )

def crear_receta(
    id_usuario,
    titulo,
    descripcion,
    tiempo_preparacion,
    porciones,
    pasos,
    ingredientes,
    imagenes
):
    conexion = obtener_conexion()
    cursor = conexion.cursor()

    try:
        consulta = """
        INSERT INTO Receta
        (
            id_usuario,
            titulo,
            descripcion,
            tiempo_preparacion,
            porciones,
            estado,
            visibilidad,
            fecha_publicacion
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """

        valores = (
            id_usuario,
            titulo,
            descripcion,
            tiempo_preparacion,
            porciones,
            True,
            True,
            date.today()
        )

        cursor.execute(consulta, valores)
        id_receta = cursor.lastrowid

        _guardar_pasos_e_ingredientes(cursor, id_receta, pasos, ingredientes)

        # Guardar TODAS las imágenes
        consulta_imagenes = """
        INSERT INTO Imagen
        (
            id_receta,
            ruta,
            principal,
            orden
        )
        VALUES (%s, %s, %s, %s)
        """

        for imagen in imagenes:
            valores_imagenes = (
                id_receta,
                imagen["ruta"],
                imagen["principal"],
                imagen["orden"]
            )

            cursor.execute(consulta_imagenes, valores_imagenes)

        conexion.commit()
        return id_receta

    except Exception:
        conexion.rollback()
        raise

    finally:
        cursor.close()
        conexion.close()


def eliminar_receta(id_receta, id_usuario=None):
    conexion = obtener_conexion()
    cursor = conexion.cursor()

    try:
        if id_usuario is None:
            consulta = """
            UPDATE Receta
            SET estado = 0
            WHERE id_receta = %s
            """
            valores = (id_receta,)
        else:
            consulta = """
            UPDATE Receta
            SET estado = 0
            WHERE id_receta = %s
              AND id_usuario = %s
            """
            valores = (id_receta, id_usuario)

        cursor.execute(consulta, valores)
        conexion.commit()

        return cursor.rowcount > 0

    except Exception:
        conexion.rollback()
        raise

    finally:
        cursor.close()
        conexion.close()


def buscar_receta(id_receta):
    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)

    try:
        consulta = """
        SELECT *
        FROM Receta
        WHERE id_receta = %s
          AND estado = 1
        """

        cursor.execute(consulta, (id_receta,))
        return cursor.fetchone()

    finally:
        cursor.close()
        conexion.close()


def listar_recetas_previa(id_usuario=None):
    conexion = obtener_conexion()
    cursor = conexion.cursor()

    consulta = """
    SELECT
        r.id_receta,
        r.id_usuario,
        r.titulo,
        r.descripcion,
        u.nombre_usuario,
        u.foto_perfil,
        i.id_imagen,
        i.ruta AS imagen_principal,
        (
            SELECT COUNT(*)
            FROM Reaccion re
            WHERE re.id_receta = r.id_receta
              AND re.`like` = 1
        ) AS likes,
        (
            SELECT COUNT(*)
            FROM Reaccion re
            WHERE re.id_receta = r.id_receta
              AND re.`like` = 0
        ) AS dislikes,
        (
            SELECT COUNT(*)
            FROM Comentario c
            WHERE c.id_receta = r.id_receta
        ) AS comentarios,
                mi.`like` AS mi_reaccion,
        (
            SELECT GROUP_CONCAT(
                DISTINCT COALESCE(ing.nombre, ri.TEXTo_libre)
                SEPARATOR '||'
            )
            FROM RecetaIngrediente AS ri
            LEFT JOIN Ingrediente AS ing
                ON ing.id_ingrediente = ri.id_ingrediente
            WHERE ri.id_receta = r.id_receta
        ) AS ingredientes,
        r.tiempo_preparacion
    FROM Receta AS r
    INNER JOIN Usuario AS u
        ON r.id_usuario = u.id_usuario
    LEFT JOIN Imagen AS i
        ON r.id_receta = i.id_receta
       AND i.principal = 1
    LEFT JOIN Reaccion AS mi
        ON mi.id_receta = r.id_receta
       AND mi.id_usuario = %s
    WHERE r.estado = 1
    ORDER BY r.fecha_publicacion DESC, r.id_receta DESC
    """

    try:
        cursor.execute(consulta, (id_usuario,))
        return cursor.fetchall()

    finally:
        cursor.close()
        conexion.close()


def reaccionar_receta(id_usuario, id_receta, like):
    conexion = obtener_conexion()
    cursor = conexion.cursor()

    try:
        consulta_buscar = """
        SELECT id_reaccion, `like`
        FROM Reaccion
        WHERE id_usuario = %s
          AND id_receta = %s
        """

        cursor.execute(consulta_buscar, (id_usuario, id_receta))
        existente = cursor.fetchone()

        if existente is None:
            consulta_insert = """
            INSERT INTO Reaccion
                (id_usuario, id_receta, `like`, fecha)
            VALUES (%s, %s, %s, %s)
            """

            cursor.execute(
                consulta_insert,
                (id_usuario, id_receta, like, date.today())
            )

            resultado = "creada"

        else:
            id_reaccion, like_actual = existente

            if like_actual == like:
                consulta_delete = """
                DELETE FROM Reaccion
                WHERE id_reaccion = %s
                """

                cursor.execute(consulta_delete, (id_reaccion,))
                resultado = "eliminada"

            else:
                consulta_update = """
                UPDATE Reaccion
                SET `like` = %s, fecha = %s
                WHERE id_reaccion = %s
                """

                cursor.execute(
                    consulta_update,
                    (like, date.today(), id_reaccion)
                )

                resultado = "actualizada"

        conexion.commit()
        return resultado

    except Exception:
        conexion.rollback()
        raise

    finally:
        cursor.close()
        conexion.close()


def traer_receta(id_receta):

    conexion = None
    cursor = None

    try:
        conexion = obtener_conexion()
        cursor = conexion.cursor(dictionary=True)

        # Datos principales de la receta y su autor
        consulta1 = """
            SELECT
                r.id_receta,
                r.id_usuario,
                r.titulo,
                r.descripcion,
                r.tiempo_preparacion,
                r.porciones,
                u.nombre_usuario,
                u.foto_perfil
            FROM Receta AS r
            INNER JOIN Usuario AS u
                ON r.id_usuario = u.id_usuario
            WHERE r.id_receta = %s
        """

        cursor.execute(consulta1, (id_receta,))
        datos_receta = cursor.fetchone()

        if datos_receta is None:
            return None

        # Ingredientes
        consulta2 = """
            SELECT
                ri.id_ingrediente,
                ri.cantidad,
                ri.unidad,
                ri.TEXTo_libre
            FROM RecetaIngrediente AS ri
            WHERE ri.id_receta = %s
        """

        cursor.execute(consulta2, (id_receta,))
        ingredientes = cursor.fetchall()

        # Pasos de preparación
        consulta3 = """
            SELECT
                p.numero,
                p.descripcion_paso
            FROM Paso AS p
            WHERE p.id_receta = %s
            ORDER BY p.numero
        """

        cursor.execute(consulta3, (id_receta,))
        pasos = cursor.fetchall()

        # Todas las imágenes, ordenadas
        consulta4 = """
            SELECT
                i.id_imagen,
                i.ruta,
                i.principal,
                i.orden
            FROM Imagen AS i
            WHERE i.id_receta = %s
            ORDER BY i.orden
        """

        cursor.execute(consulta4, (id_receta,))
        imagenes = cursor.fetchall()

        return {
            "receta": datos_receta,
            "ingredientes": ingredientes,
            "pasos": pasos,
            "imagenes": imagenes
        }

    finally:
        if cursor is not None:
            cursor.close()

        if conexion is not None:
            conexion.close()

#comentario utilizado para actualizar y dejar funcionando el servidor

# ---------------------------------------------------------------
# PERFIL: recetas del usuario
# ---------------------------------------------------------------

def listar_mis_recetas(id_usuario):
    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)

    consulta = """
    SELECT
        r.id_receta,
        r.titulo,
        r.descripcion,
        r.tiempo_preparacion,
        r.porciones,
        i.ruta AS imagen_principal
    FROM Receta AS r
    LEFT JOIN Imagen AS i
        ON r.id_receta = i.id_receta
       AND i.principal = 1
    WHERE r.id_usuario = %s
      AND r.estado = 1
    ORDER BY r.id_receta DESC
    """

    try:
        cursor.execute(consulta, (id_usuario,))
        return cursor.fetchall()

    finally:
        cursor.close()
        conexion.close()


def editar_receta(
    id_receta,
    id_usuario,
    titulo,
    descripcion,
    tiempo_preparacion,
    porciones
):
    conexion = obtener_conexion()
    cursor = conexion.cursor()

    consulta = """
    UPDATE Receta
    SET titulo = %s,
        descripcion = %s,
        tiempo_preparacion = %s,
        porciones = %s
    WHERE id_receta = %s
      AND id_usuario = %s
      AND estado = 1
    """

def actualizar_receta_completa(
    id_receta, id_usuario, titulo, descripcion, tiempo_preparacion, porciones,
    pasos, ingredientes, ids_imagenes_conservadas, rutas_nuevas
):
    conexion = obtener_conexion()
    cursor = conexion.cursor()

    try:
        # Solo el dueño puede editar (se chequea aparte: rowcount es 0 si no cambió nada)
        cursor.execute(
            "SELECT 1 FROM Receta WHERE id_receta = %s AND id_usuario = %s AND estado = 1",
            (id_receta, id_usuario)
        )
        if cursor.fetchone() is None:
            return False

        cursor.execute(
            """UPDATE Receta
               SET titulo = %s, descripcion = %s, tiempo_preparacion = %s, porciones = %s
               WHERE id_receta = %s""",
            (titulo, descripcion, tiempo_preparacion, porciones, id_receta)
        )

        # Pasos e ingredientes: se reemplazan por lo que mandó el formulario
        cursor.execute("DELETE FROM Paso WHERE id_receta = %s", (id_receta,))
        cursor.execute("DELETE FROM RecetaIngrediente WHERE id_receta = %s", (id_receta,))
        _guardar_pasos_e_ingredientes(cursor, id_receta, pasos, ingredientes)

        # Imágenes: se borran las que el usuario quitó y se reordenan las que quedan
        if ids_imagenes_conservadas:
            marcas = ",".join(["%s"] * len(ids_imagenes_conservadas))
            cursor.execute(
                f"DELETE FROM Imagen WHERE id_receta = %s AND id_imagen NOT IN ({marcas})",
                (id_receta, *ids_imagenes_conservadas)
            )
        else:
            cursor.execute("DELETE FROM Imagen WHERE id_receta = %s", (id_receta,))

        for orden, id_imagen in enumerate(ids_imagenes_conservadas, start=1):
            cursor.execute(
                "UPDATE Imagen SET orden = %s, principal = %s WHERE id_imagen = %s AND id_receta = %s",
                (orden, 1 if orden == 1 else 0, id_imagen, id_receta)
            )

        # Las nuevas van al final; la primera de todas es la principal
        for i, ruta in enumerate(rutas_nuevas):
            orden = len(ids_imagenes_conservadas) + i + 1
            cursor.execute(
                "INSERT INTO Imagen (id_receta, ruta, principal, orden) VALUES (%s, %s, %s, %s)",
                (id_receta, ruta, 1 if orden == 1 else 0, orden)
            )

        conexion.commit()
        return True

    except Exception:
        conexion.rollback()
        raise

    finally:
        cursor.close()
        conexion.close()