import psycopg

from modelo.conexion import ConexionBD


class UsuarioDAO:
    def validar(self, nickname: str, password: str) -> dict[str, str] | None:
        if not nickname or not password:
            return None

        nickname = nickname.strip()
        if not nickname:
            return None

        conexion = ConexionBD()
        try:
            conn = conexion.conectar()
            with conn.cursor() as cursor:
                cursor.execute(
                    "SELECT nickname, nombre "
                    "FROM mantenimiento.validar_usuario(%s, %s)",
                    (nickname, password),
                )
                usuario = cursor.fetchone()
            if usuario is None:
                return None
            return {
                "nickname": usuario["nickname"],
                "nombre": usuario["nombre"],
            }
        except psycopg.Error:
            conexion.deshacer()
            raise
        except Exception:
            conexion.deshacer()
            raise
        finally:
            conexion.desconectar()
