from decimal import Decimal

import psycopg

from modelo.dao import ProductoDAO


def mensaje_error(error: psycopg.Error) -> str:
    return error.diag.message_primary or str(error)


def main() -> None:
    dao = ProductoDAO()
    clave_prueba = "TST001"
    insertado = False

    try:
        print("Productos existentes:")
        for producto in dao.consultar():
            print(producto)

        resultado = dao.insertar(
            clave_prueba,
            "Producto de prueba DAO",
            "pieza",
            Decimal("25.50"),
            10,
        )
        print("\nInsertar:", resultado)
        insertado = True

        print("\nBuscar:", dao.buscar(clave_prueba))
        print(
            "\nModificar:",
            dao.modificar(
                clave_prueba,
                "Producto de prueba modificado",
                "pieza",
                Decimal("30.00"),
                15,
            ),
        )

        try:
            dao.insertar("TST002", "", "pieza", "1.00", 1)
        except psycopg.Error as error:
            print("\nRechazo de producto inválido:", mensaje_error(error))
        else:
            raise AssertionError(
                "El procedimiento aceptó un producto con descripción vacía."
            )
    finally:
        if insertado:
            print("\nEliminar:", dao.eliminar(clave_prueba))


if __name__ == "__main__":
    main()
