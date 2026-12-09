import os

from dotenv import load_dotenv
from flask import Flask, render_template

load_dotenv()

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY")


@app.get("/")
def inicio():
    return render_template("index.html")


@app.get("/servicios")
def servicios():
    return render_template("servicios.html")


@app.get("/contacto")
def contacto():
    return render_template("contactos.html")


@app.get("/productos")
def productos():
    return render_template("productos.html")


if __name__ == "__main__":
    app.run()