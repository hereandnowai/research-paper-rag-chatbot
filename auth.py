"""auth.py: demo login and roles. Use a real identity provider in production."""
import base64, hashlib, hmac, time  # signing tools
import config  # secret key

USERS = {  # demo accounts: name -> (password, role)
    "emma": ("guest123", "guest"),  # classic papers only
    "liam": ("research123", "researcher"),  # all papers
    "olivia": ("admin123", "admin"),  # papers and team notes
}  # demo passwords, never for real use


def sign(text):  # tamper-proof signature
    return hmac.new(config.SECRET_KEY.encode(), text.encode(), hashlib.sha256).hexdigest()  # HMAC


def login(username, password):  # returns a token, or None
    stored = USERS.get(username)  # find the account
    if not stored or not hmac.compare_digest(stored[0].encode(), password.encode()):  # wrong name or password
        return None  # refuse
    payload = f"{username}:{int(time.time()) + 8 * 3600}"  # valid for 8 hours
    return base64.urlsafe_b64encode(f"{payload}:{sign(payload)}".encode()).decode()  # the token


def current_user(token):  # returns (username, role), or None
    try:  # a broken token must not crash
        username, expires, signature = base64.urlsafe_b64decode(token).decode().split(":")  # open it
    except ValueError:  # not our format
        return None  # refuse
    if not hmac.compare_digest(sign(f"{username}:{expires}"), signature) or time.time() > int(expires):  # fake or old
        return None  # refuse
    return username, USERS[username][1]  # the role comes from the server, never from the browser
