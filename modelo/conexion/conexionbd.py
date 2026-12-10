import os
from pathlib import Path
from typing import Any

import psycopg
from dotenv import load_dotenv
from psycopg.errors import Diagnostic
from psycopg.rows import dict_row

load_dotenv(dotenv_path=Path(__file__).resolve().parents[2] / ".env")


class ConexionBD:
    def __init__(self) -> None:
        self._conexion: psycopg.Connection[dict[str, Any]] | None = None
        self._avisos: list[str] = []

    def conectar(self) -> psycopg.Connection[dict[str, Any]]:
        if self._conexion is not None and not self._conexion.closed:
            return self._conexion

        variables_requeridas = (
            "DB_HOST",
            "DB_PORT",
            "DB_NAME",
            "DB_USER",
            "DB_PASSWORD",
        )
        faltantes = [nombre for nombre in variables_requeridas if not os.getenv(nombre)]
        if faltantes:
            raise RuntimeError(
                "Faltan variables de conexión en .env: " + ", ".join(faltantes)
            )

        self._avisos.clear()
        self._conexion = psycopg.connect(
            host=os.getenv("DB_HOST"),
            port=int(os.getenv("DB_PORT", "")),
            dbname=os.getenv("DB_NAME"),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD"),
            row_factory=dict_row,
        )
        self._conexion.add_notice_handler(self._guardar_aviso)
        return self._conexion

    def desconectar(self) -> None:
        conexion = self._conexion
        self._conexion = None
        if conexion is not None and not conexion.closed:
            conexion.close()
            print("Conexión a PostgreSQL cerrada.")

    def obtener_conexion(self) -> psycopg.Connection[dict[str, Any]]:
        if self._conexion is None or self._conexion.closed:
            raise RuntimeError("No hay una conexión abierta con PostgreSQL.")
        return self._conexion

    def confirmar(self) -> None:
        self.obtener_conexion().commit()

    def deshacer(self) -> None:
        if self._conexion is not None and not self._conexion.closed:
            self._conexion.rollback()

    def obtener_avisos(self) -> list[str]:
        avisos = self._avisos.copy()
        self._avisos.clear()
        return avisos

    def _guardar_aviso(self, diag: Diagnostic) -> None:
        if diag.message_primary:
            self._avisos.append(diag.message_primary)