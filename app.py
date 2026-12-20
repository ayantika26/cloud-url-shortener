from flask import Flask, render_template, request, redirect
import sqlite3
import string
import random
import qrcode
import os

app = Flask(__name__)
DB_NAME = "urls.db"


def init_db():
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS urls (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            original_url TEXT NOT NULL,
            short_code TEXT UNIQUE NOT NULL,
            clicks INTEGER DEFAULT 0
        )
    """)
    conn.commit()
    conn.close()


def generate_short_code(length=6):
    chars = string.ascii_letters + string.digits
    return ''.join(random.choice(chars) for _ in range(length))


@app.route("/", methods=["GET", "POST"])
def home():
    short_url = None
    clicks = 0
    error = None

    if request.method == "POST":
        original_url = request.form["url"]
        custom_code = request.form.get("custom")

        short_code = custom_code if custom_code else generate_short_code()

        conn = sqlite3.connect(DB_NAME)
        cur = conn.cursor()

        try:
            cur.execute(
                "INSERT INTO urls (original_url, short_code) VALUES (?, ?)",
                (original_url, short_code)
            )
            conn.commit()

            short_url = request.host_url + short_code

            # QR Code
            qr = qrcode.make(short_url)
            qr.save("static/qr.png")

        except sqlite3.IntegrityError:
            error = "❌ Custom short URL already exists!"

        conn.close()

    return render_template(
        "index.html",
        short_url=short_url,
        clicks=clicks,
        error=error
    )


@app.route("/<short_code>")
def redirect_url(short_code):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()

    cur.execute(
        "SELECT original_url FROM urls WHERE short_code = ?",
        (short_code,)
    )
    row = cur.fetchone()

    if row:
        cur.execute(
            "UPDATE urls SET clicks = clicks + 1 WHERE short_code = ?",
            (short_code,)
        )
        conn.commit()
        conn.close()
        return redirect(row[0])
    else:
        conn.close()
        return "URL not found", 404


if __name__ == "__main__":
    init_db()
    app.run(debug=True)

