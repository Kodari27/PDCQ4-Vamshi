from flask import Flask, redirect, request, url_for, session, render_template
from google_auth_oauthlib.flow import Flow
from google.oauth2 import id_token
import google.auth.transport.requests
import os
from datetime import datetime
import pytz

app = Flask(__name__)
app.secret_key = "vamshi_random_secret_key"  

# allow HTTP for local development
os.environ["OAUTHLIB_INSECURE_TRANSPORT"] = "1"

CLIENT_SECRETS_FILE = "credentials.json"

flow = Flow.from_client_secrets_file(
    CLIENT_SECRETS_FILE,
    scopes=[
        "https://www.googleapis.com/auth/userinfo.email",
        "https://www.googleapis.com/auth/userinfo.profile",
        "openid",
    ],
    redirect_uri="http://127.0.0.1:5000/callback"
)


###############################################
#               HOME PAGE
###############################################
@app.route("/")
def home():
    return render_template("home.html")


###############################################
#               LOGIN
###############################################
@app.route("/login")
def login():
    authorization_url, state = flow.authorization_url(prompt="consent")
    session["state"] = state
    return redirect(authorization_url)


###############################################
#               GOOGLE CALLBACK
###############################################
@app.route("/callback")
def callback():
    # Fetch token from Google
    flow.fetch_token(authorization_response=request.url)

    # Validate state
    if session.get("state") != request.args.get("state"):
        return "Try again.", 400

    credentials = flow.credentials
    request_session = google.auth.transport.requests.Request()

    # Verify token
    id_info = id_token.verify_oauth2_token(
        credentials._id_token,
        request_session,
        flow.client_config["client_id"]
    )

    # Save Login Session
    session["user"] = {
        "name": id_info.get("name"),
        "email": id_info.get("email"),
        "picture": id_info.get("picture")
    }

    return redirect("/profile")


###############################################
#               PROFILE PAGE
###############################################
@app.route("/profile")
def profile():
    if "user" not in session:
        return redirect("/")

    user = session["user"]
    india_time = datetime.now(pytz.timezone("Asia/Kolkata")).strftime("%Y-%m-%d %H:%M:%S")

    return render_template("profile.html", user=user, india_time=india_time)


###############################################
#               LOGOUT
###############################################
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


###############################################
#            PHASE 2 — DESIGN INPUT PAGE
###############################################
@app.route("/design")
def design():
    if "user" not in session:           # FIXED
        return redirect("/")
    return render_template("design.html")


###############################################
#            PHASE 2 — GENERATE PATTERN
###############################################

@app.route("/generate", methods=["POST"])
def generate():
    if "user" not in session:
        return redirect("/")

    # user input
    try:
        n = int(request.form["lines"])
    except Exception:
        n = 0

    if n < 1:
        return render_template("design.html", output="")

    # source phrase and a long repeated sequence so we never run out
    source = "FORMULAQSOLUTIONS"
    seq = source * 20   # repeat enough (safe for up to 100 lines)

    output_lines = []
    cursor = 0  # read pointer into seq

    S = "FORMULAQSOLUTIONS"
    L = len(S)

    # --- FIX: use integer half for mid so even n centers correctly ---
    mid = n // 2
    W = 2 * mid + 1  # maximum width at center
    range_len = 0 
    if n % 2 == 1:
        range_len = n
    else:
        range_len = n+1

    for i in range(range_len):
        d = abs(mid - i)
        width = W - 2 * d
        # rotated string for this row
        start = i % L
        rotated = S[start:] + S[:start]

        # band and continuous decision (universal rule we derived)
        band = mid - d
        is_cont = (band % 2 == 0 and width > 1)

        # build the line with cyclic indexing when needed
        if width == 1:
            line = rotated[0]
        elif n//2 == i:
            left = rotated[0]
            right = rotated[(width - 1) % L]
            line = left + "-" * (width//2 - 1) + "|" + "-" * (width//2 - 1) + right
        else:
            left = rotated[0]
            right = rotated[(width - 1) % L]
            line = left + " " * (width//2 - 1) + "|" + " " * (width//2 - 1) + right
        output_lines.append(line)

    # join with newline and return
    centered_lines = [line.center(W) for line in output_lines]
    output_text = "\n".join(centered_lines)
    return render_template("design.html", output=output_text)


###############################################
#               RUN APP
###############################################
if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
