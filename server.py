import os
from decimal import Decimal, InvalidOperation
from functools import wraps

import psycopg
from dotenv import load_dotenv
from flask import Flask, flash, redirect, render_template, request, session

from modelo.dao.producto_dao import ProductoDAO
from modelo.dao.usuario_dao import UsuarioDAO

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY")


def login_required(view_func):
    @wraps(view_func)
    def wrapped_view(*args, **kwargs):
        if "nickname" not in session:
            flash(
                "Debes iniciar sesión para acceder a esta sección.",
                "warning",
            )
            return redirect("/login")
        return view_func(*args, **kwargs)

    return wrapped_view


def validar_datos_producto(formulario):
    campos = ("clave", "descripcion", "unidad", "precio", "existencia")
    datos_originales = {campo: formulario.get(campo, "") for campo in campos}
    datos = {campo: valor.strip() for campo, valor in datos_originales.items()}
    errores = []

    nombres = {
        "clave": "La clave",
        "descripcion": "La descripción",
        "unidad": "La unidad",
        "precio": "El precio",
        "existencia": "La existencia",
    }
    for campo, nombre in nombres.items():
        if not datos[campo]:
            errores.append(f"{nombre} es obligatorio.")

    longitudes_maximas = {
        "clave": 6,
        "descripcion": 80,
        "unidad": 10,
    }
    for campo, maximo in longitudes_maximas.items():
        if len(datos[campo]) > maximo:
            errores.append(
                f"{nombres[campo]} no puede superar {maximo} caracteres."
            )

    precio = None
    if datos["precio"]:
        try:
            precio = Decimal(datos["precio"])
            if not precio.is_finite() or precio < 0:
                errores.append("El precio debe ser un número válido no negativo.")
        except InvalidOperation:
            errores.append("El precio debe ser un número decimal válido.")

    existencia = None
    if datos["existencia"]:
        try:
            existencia = int(datos["existencia"])
            if existencia < 0:
                errores.append("La existencia no puede ser negativa.")
        except ValueError:
            errores.append("La existencia debe ser un número entero válido.")

    datos_validados = {
        "clave": datos["clave"],
        "descripcion": datos["descripcion"],
        "unidad": datos["unidad"],
        "precio": precio,
        "existencia": existencia,
    }
    return datos_originales, datos_validados, errores


@app.get("/")
def inicio():
    return render_template("index.html")


@app.get("/servicios")
def servicios():
    return render_template("servicios.html")


@app.get("/contacto")
def contacto():
    return render_template("contactos.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if "nickname" in session:
        return redirect("/productos")

    if request.method == "POST":
        nickname = request.form.get("nickname", "")
        password = request.form.get("password", "")

        try:
            usuario = UsuarioDAO().validar(nickname, password)
        except (psycopg.Error, RuntimeError, ValueError):
            flash(
                "No fue posible validar las credenciales por un error de conexión con la base de datos.",
                "danger",
            )
            return render_template("errorbd.html"), 503

        if usuario is not None:
            session["nickname"] = usuario["nickname"]
            session["nombre"] = usuario["nombre"]
            flash(f"Bienvenido, {usuario['nombre']}.", "success")
            return redirect("/productos")

        flash("Nickname o contraseña incorrectos.", "danger")

    return render_template("login.html")


@app.get("/logout")
def logout():
    session.clear()
    flash("Has cerrado sesión correctamente.", "info")
    return redirect("/login")


@app.get("/productos")
@login_required
def productos():
    clave = request.args.get("clave", "").strip()

    try:
        if clave:
            producto = ProductoDAO().buscar(clave)
            lista_productos = [producto] if producto is not None else []
        else:
            lista_productos = ProductoDAO().consultar()

        for producto in lista_productos:
            producto["clave"] = (producto.get("clave") or "").strip()
            producto["unidad"] = (producto.get("unidad") or "").strip()
            precio = producto.get("precio")
            producto["precio"] = str(precio).strip() if precio is not None else ""
    except (psycopg.Error, RuntimeError, ValueError):
        return render_template("errorbd.html"), 503

    return render_template(
        "productos.html",
        productos=lista_productos,
        clave_busqueda=clave,
    )


@app.route("/productos/nuevo", methods=["GET", "POST"])
@login_required
def nuevo_producto():
    if request.method == "GET":
        return render_template(
            "producto_form.html",
            modo="nuevo",
            producto={},
        )

    datos_originales, datos, errores = validar_datos_producto(request.form)
    if errores:
        for error in errores:
            flash(error, "danger")
        return render_template(
            "producto_form.html",
            modo="nuevo",
            producto=datos_originales,
        )

    try:
        mensaje = ProductoDAO().insertar(
            datos["clave"],
            datos["descripcion"],
            datos["unidad"],
            datos["precio"],
            datos["existencia"],
        )
    except psycopg.Error as error:
        diagnostico = error.diag
        mensaje_error = (
            diagnostico.message_primary if diagnostico is not None else None
        ) or str(error)
        flash(mensaje_error, "danger")
        return render_template(
            "producto_form.html",
            modo="nuevo",
            producto=datos_originales,
        )

    flash(mensaje, "success")
    return redirect("/productos")


@app.route("/productos/editar/<clave>", methods=["GET", "POST"])
@login_required
def editar_producto(clave):
    dao = ProductoDAO()

    if request.method == "GET":
        try:
            producto = dao.buscar(clave)
        except (psycopg.Error, RuntimeError, ValueError):
            return render_template("errorbd.html"), 503

        if producto is None:
            flash("No se encontró el producto solicitado.", "danger")
            return redirect("/productos")

        precio = str(producto.get("precio", ""))
        producto["precio"] = precio.replace("$", "").replace(",", "").strip()
        return render_template(
            "producto_form.html",
            modo="editar",
            producto=producto,
        )

    formulario = request.form.to_dict()
    formulario["clave"] = clave
    datos_originales, datos, errores = validar_datos_producto(formulario)
    if errores:
        for error in errores:
            flash(error, "danger")
        return render_template(
            "producto_form.html",
            modo="editar",
            producto=datos_originales,
        )

    try:
        mensaje = dao.modificar(
            datos["clave"],
            datos["descripcion"],
            datos["unidad"],
            datos["precio"],
            datos["existencia"],
        )
    except (psycopg.Error, RuntimeError, ValueError) as error:
        diagnostico = error.diag if isinstance(error, psycopg.Error) else None
        mensaje_error = (
            diagnostico.message_primary if diagnostico is not None else None
        ) or str(error)
        flash(mensaje_error, "danger")
        return render_template(
            "producto_form.html",
            modo="editar",
            producto=datos_originales,
        )

    categoria = "success" if "correctamente" in mensaje.lower() else "warning"
    flash(mensaje, categoria)
    return redirect("/productos")


@app.route("/productos/eliminar/<clave>", methods=["POST"])
@login_required
def eliminar_producto(clave):
    try:
        mensaje = ProductoDAO().eliminar(clave)
    except (psycopg.Error, RuntimeError, ValueError) as error:
        diagnostico = error.diag if isinstance(error, psycopg.Error) else None
        mensaje_error = (
            diagnostico.message_primary if diagnostico is not None else None
        ) or str(error)
        flash(mensaje_error, "danger")
        return redirect("/productos")

    categoria = "success" if "correctamente" in mensaje.lower() else "warning"
    flash(mensaje, categoria)
    return redirect("/productos")


if __name__ == "__main__":
    app.run()
