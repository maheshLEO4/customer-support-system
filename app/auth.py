import base64, hashlib, hmac, json, os, sys, time, getpass
from fastapi import Header, HTTPException, Depends
from .db import Session, User

def _hash(password, salt):
    return hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1).hex()

def create_user(email, password, role):
    if role not in ("admin", "agent", "customer") or len(password) < 8: raise ValueError("Bad role or short password")
    salt = os.urandom(16)
    with Session.begin() as db:
        db.merge(User(email=email.lower(), role=role, password_hash=f"{salt.hex()}:{_hash(password, salt)}"))

def _sign(data):
    key = os.getenv("SECRET_KEY", "")
    if len(key) < 32: raise HTTPException(500, "SECRET_KEY must be at least 32 characters")
    return hmac.new(key.encode(), data.encode(), "sha256").hexdigest()

def login_user(email, password):
    with Session() as db: u = db.get(User, email.lower())
    salt, digest = u.password_hash.split(":") if u else ("00" * 16, "")
    if not hmac.compare_digest(_hash(password, bytes.fromhex(salt)), digest):
        raise HTTPException(401, "Wrong email or password")
    data = base64.urlsafe_b64encode(json.dumps({"sub": u.email, "exp": time.time() + 8 * 3600}).encode()).decode()
    return {"token": f"{data}.{_sign(data)}", "role": u.role}

def current(authorization: str = Header("")):
    """None for anonymous; 401 for a bad or expired token."""
    if not authorization: return None
    try:
        data, sig = authorization.removeprefix("Bearer ").split(".")
        if not hmac.compare_digest(sig.encode(), _sign(data).encode()): raise ValueError
        claims = json.loads(base64.urlsafe_b64decode(data))
        if claims["exp"] < time.time(): raise ValueError
    except (ValueError, KeyError):
        raise HTTPException(401, "Sign in again")
    with Session() as db: u = db.get(User, claims["sub"])  # role is read fresh
    if not u: raise HTTPException(401, "Sign in again")
    return {"sub": u.email, "role": u.role}

def require(*roles):
    def check(user=Depends(current)):
        if not user: raise HTTPException(401, "Sign in first")
        if user["role"] not in roles: raise HTTPException(403, "Not allowed for your role")
        return user
    return check

if __name__ == "__main__":
    create_user(sys.argv[1], getpass.getpass("Password (8+ characters): "), sys.argv[2]); print("Saved")
