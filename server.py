import os
from functools import wraps

import psycopg
from dotenv import load_dotenv
from flask import Flask, flash, redirect, render_template, request, session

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
    return render_template("productos.html")


if __name__ == "__main__":
    app.run()