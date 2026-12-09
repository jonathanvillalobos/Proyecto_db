from decimal import Decimal
from typing import Any

import psycopg

from modelo.conexion import ConexionBD


class ProductoDAO:
    def consultar(self) -> list[dict[str, Any]]:
        conexion = ConexionBD()
        try:
            conn = conexion.conectar()
            with conn.cursor() as cursor:
                cursor.execute("SELECT * FROM inventario.fn_obtener_productos()")
                productos = cursor.fetchall()
            for producto in productos:
                if producto["clave"] is not None:
                    producto["clave"] = producto["clave"].strip()
                if producto["unidad"] is not None:
                    producto["unidad"] = producto["unidad"].strip()
            return productos
        except psycopg.Error:
            conexion.deshacer()
            raise
        except Exception:
            conexion.deshacer()
            raise
        finally:
            conexion.desconectar()

    def buscar(self, clave: str) -> dict[str, Any] | None:
        conexion = ConexionBD()
        try:
            conn = conexion.conectar()
            with conn.cursor() as cursor:
                cursor.execute(
                    "SELECT * FROM inventario.fn_obtener_producto_por_clave(%s)",
                    (clave,),
                )
                producto = cursor.fetchone()
            if producto is not None:
                if producto["clave"] is not None:
                    producto["clave"] = producto["clave"].strip()
                if producto["unidad"] is not None:
                    producto["unidad"] = producto["unidad"].strip()
            return producto
        except psycopg.Error:
            conexion.deshacer()
            raise
        except Exception:
            conexion.deshacer()
            raise
        finally:
            conexion.desconectar()

    def insertar(
        self,
        clave: str,
        descripcion: str,
        unidad: str,
        precio: Decimal | str,
        existencia: int,
    ) -> str:
        """Relanza los errores de PostgreSQL después de deshacer la transacción."""
        conexion = ConexionBD()
        try:
            conn = conexion.conectar()
            with conn.cursor() as cursor:
                cursor.execute(
                    "CALL inventario.sp_insertar_producto"
                    "(%s, %s, %s, CAST(%s AS numeric)::money, %s)",
                    (clave, descripcion, unidad, precio, existencia),
                )
            conexion.confirmar()
            return "Producto insertado correctamente."
        except psycopg.Error:
            conexion.deshacer()
            raise
        except Exception:
            conexion.deshacer()
            raise
        finally:
            conexion.desconectar()

    def modificar(
        self,
        clave: str,
        descripcion: str,
        unidad: str,
        precio: Decimal | str,
        existencia: int,
    ) -> str:
        conexion = ConexionBD()
        try:
            conn = conexion.conectar()
            with conn.cursor() as cursor:
                cursor.execute(
                    "CALL inventario.sp_modificar_producto"
                    "(%s, %s, %s, CAST(%s AS numeric)::money, %s)",
                    (clave, descripcion, unidad, precio, existencia),
                )
            avisos = conexion.obtener_avisos()
            if not avisos:
                raise RuntimeError(
                    "El procedimiento de modificación no devolvió ningún aviso."
                )
            conexion.confirmar()
            return avisos[-1]
        except psycopg.Error:
            conexion.deshacer()
            raise
        except Exception:
            conexion.deshacer()
            raise
        finally:
            conexion.desconectar()

    def eliminar(self, clave: str) -> str:
        conexion = ConexionBD()
        try:
            conn = conexion.conectar()
            with conn.cursor() as cursor:
                cursor.execute("CALL inventario.sp_eliminar_producto(%s)", (clave,))
            avisos = conexion.obtener_avisos()
            if not avisos:
                raise RuntimeError(
                    "El procedimiento de eliminación no devolvió ningún aviso."
                )
            conexion.confirmar()
            return avisos[-1]
        except psycopg.Error:
            conexion.deshacer()
            raise
        except Exception:
            conexion.deshacer()
            raise
        finally:
            conexion.desconectar()
