from flask import Flask, request, redirect, render_template, url_for
import random
import string
from database import get_connection, init_db

app = Flask(__name__)

def generate_short_code(length=6):
    characters = string.ascii_letters + string.digits
    return ''.join(random.choices(characters, k=length))

def create_short_url(original_url):
    conn = get_connection()
    existing = conn.execute(
        "SELECT short_code FROM urls WHERE original_url = ?", (original_url,)
    ).fetchone()
    if existing:
        conn.close()
        return existing["short_code"]
    
    while True:
        short_code = generate_short_code()
        clash = conn.execute(
            "SELECT id FROM urls WHERE short_code = ?", (short_code,)
        ).fetchone()
        if not clash:
            break
            
    conn.execute(
        "INSERT INTO urls (original_url, short_code) VALUES (?, ?)",
        (original_url, short_code)
    )
    conn.commit()
    conn.close()
    return short_code

def get_all_urls():
    conn = get_connection()
    urls = conn.execute(
        "SELECT original_url, short_code, clicks, created_at FROM urls ORDER BY created_at DESC"
    ).fetchall()
    conn.close()
    return urls

@app.route("/", methods=["GET", "POST"])
def index():
    short_url = None
    error = None
    if request.method == "POST":
        original_url = request.form.get("url", "").strip()
        if not original_url:
            error = "Please enter a URL."
        elif not original_url.startswith(("http://", "https://")):
            error = "URL must start with http:// or https://"
        else:
            short_code = create_short_url(original_url)
            short_url = request.host_url + short_code
            
    urls = get_all_urls()
    return render_template("index.html", short_url=short_url, error=error, urls=urls)

@app.route("/<short_code>")
def redirect_url(short_code):
    conn = get_connection()
    row = conn.execute(
        "SELECT original_url FROM urls WHERE short_code = ?", (short_code,)
    ).fetchone()
    if row:
        conn.execute(
            "UPDATE urls SET clicks = clicks + 1 WHERE short_code = ?", (short_code,)
        )
        conn.commit()
        conn.close()
        return redirect(row["original_url"])
    conn.close()
    return "Short URL not found.", 404

# --- FIX IS HERE ---
if __name__ == "__main__":
    init_db()              # Initializes the database
    app.run(debug=True)    # Starts the Flask server