import os
import json
import jwt
import sqlite3
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from backend.risk_engine import investigate_transaction
from pydantic import BaseModel, EmailStr
from backend.auth import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token,
)

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "opspilot.db"

app = FastAPI(title="OpsPilot API", version="1.0.0")

security = HTTPBearer()

ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "ALLOWED_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173"
    ).split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_db():
    if not DB_PATH.exists():
        raise FileNotFoundError(f"Database not found: {DB_PATH}")

    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    token = credentials.credentials
    try:
        payload = decode_access_token(token)
        user_id = int(payload["sub"])
    except (jwt.InvalidTokenError, KeyError, ValueError, TypeError):
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"}
        )

    conn = get_db()

    try:
        user = conn.execute(
            """
            SELECT id, username, email, role, is_active
            FROM users
            WHERE id = ?
            """,
            (user_id,)
        ).fetchone()

        if user is None or not user["is_active"]:
            raise HTTPException(
                status_code=401,
                detail="User not found or inactive"
            )

        return dict(user)

    finally:
        conn.close()


def require_roles(*allowed_roles):
    def role_checker(current_user: dict = Depends(get_current_user)):
        if current_user["role"] not in allowed_roles:
            raise HTTPException(
                status_code=403,
                detail="You do not have permission to perform this action"
            )

        return current_user

    return role_checker


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str
    role: str


def initialize_database():
    conn = get_db()

    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS investigation_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                transaction_id INTEGER NOT NULL,
                investigation_json TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT (
                    strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                ),
                FOREIGN KEY (transaction_id) REFERENCES transactions(id)
            )
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_investigation_transaction
            ON investigation_history(transaction_id)
        """)

        columns = conn.execute(
            "PRAGMA table_info(investigation_history)"
        ).fetchall()

        column_names = [column["name"] for column in columns]

        if "status" not in column_names:
            conn.execute("""
                ALTER TABLE investigation_history
                ADD COLUMN status TEXT NOT NULL DEFAULT 'Pending'
            """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL CHECK (
                    role IN ('Analyst', 'Manager', 'Admin')
                ),
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL DEFAULT (
                    strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                )
            )
        """)

        conn.commit()

    finally:
        conn.close()


@app.on_event("startup")
def startup_event():
    from backend.intelligence_api import (
        initialize_intelligence_tables
    )

    initialize_database()
    initialize_intelligence_tables(get_db)


@app.post("/api/auth/login")
def login(user: LoginRequest):
    conn = get_db()

    try:
        row = conn.execute(
            """
            SELECT id, username, email, password_hash, role, is_active
            FROM users
            WHERE email = ?
            """,
            (user.email,)
        ).fetchone()

        if row is None or not verify_password(
            user.password,
            row["password_hash"]
        ):
            raise HTTPException(
                status_code=401,
                detail="Invalid email or password"
            )

        if not row["is_active"]:
            raise HTTPException(
                status_code=403,
                detail="Account is inactive"
            )

        token = create_access_token(
            user_id=row["id"],
            role=row["role"]
        )

        return {
            "access_token": token,
            "token_type": "bearer",
            "user": {
                "id": row["id"],
                "username": row["username"],
                "email": row["email"],
                "role": row["role"]
            }
        }

    finally:
        conn.close()


@app.post("/api/users")
def create_user(
    user: UserCreate,
    current_user: dict = Depends(require_roles("Admin"))
):
    allowed_roles = ["Analyst", "Manager", "Admin"]

    if user.role not in allowed_roles:
        raise HTTPException(
            status_code=400,
            detail="Invalid role"
        )

    if len(user.password) < 12:
        raise HTTPException(
            status_code=400,
            detail="Password must be at least 12 characters"
        )

    conn = get_db()

    try:
        conn.execute(
            """
            INSERT INTO users (
                username, email, password_hash, role
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                user.username,
                user.email,
                hash_password(user.password),
                user.role
            )
        )

        conn.commit()

        return {
            "message": "User created successfully",
            "username": user.username,
            "email": user.email,
            "role": user.role
        }

    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=409,
            detail="Username or email already exists"
        )

    finally:
        conn.close()


@app.get("/api/users")
def get_users(
    current_user: dict = Depends(require_roles("Admin"))
):
    conn = get_db()

    try:
        rows = conn.execute(
            """
            SELECT
                id,
                username,
                email,
                role,
                is_active,
                created_at
            FROM users
            ORDER BY id
            """
        ).fetchall()

        return {
            "total_users": len(rows),
            "users": [dict(row) for row in rows]
        }

    finally:
        conn.close()


@app.patch("/api/users/{user_id}/status")
def update_user_status(
    user_id: int,
    is_active: int,
    current_user: dict = Depends(require_roles("Admin"))
):
    if is_active not in [0, 1]:
        raise HTTPException(
            status_code=400,
            detail="is_active must be 0 or 1"
        )

    conn = get_db()

    try:
        user = conn.execute(
            "SELECT id FROM users WHERE id = ?",
            (user_id,)
        ).fetchone()

        if user is None:
            raise HTTPException(
                status_code=404,
                detail="User not found"
            )

        if user_id == current_user["id"] and is_active == 0:
            raise HTTPException(
                status_code=400,
                detail="You cannot deactivate your own account"
            )

        conn.execute(
            """
            UPDATE users
            SET is_active = ?
            WHERE id = ?
            """,
            (is_active, user_id)
        )

        conn.commit()

        return {
            "message": "User status updated successfully",
            "user_id": user_id,
            "is_active": is_active,
            "status": "Active" if is_active == 1 else "Deactivated"
        }

    finally:
        conn.close()


@app.patch("/api/users/{user_id}/role")
def update_user_role(
    user_id: int,
    role: str,
    current_user: dict = Depends(require_roles("Admin"))
):
    allowed_roles = ["Analyst", "Manager", "Admin"]

    if role not in allowed_roles:
        raise HTTPException(
            status_code=400,
            detail="Invalid role"
        )

    conn = get_db()

    try:
        user = conn.execute(
            "SELECT id FROM users WHERE id = ?",
            (user_id,)
        ).fetchone()

        if user is None:
            raise HTTPException(
                status_code=404,
                detail="User not found"
            )

        conn.execute(
            """
            UPDATE users
            SET role = ?
            WHERE id = ?
            """,
            (role, user_id)
        )

        conn.commit()

        return {
            "message": "User role updated successfully",
            "user_id": user_id,
            "role": role
        }

    finally:
        conn.close()


@app.get("/api/auth/me")
def get_my_profile(current_user: dict = Depends(get_current_user)):
    return {
        "user": current_user
    }


@app.get("/")
def home():
    return {"message": "Welcome to OpsPilot API"}


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.get("/api/dashboard")
def get_dashboard(
    current_user: dict = Depends(
        require_roles("Analyst", "Manager", "Admin")
    )
):
    conn = get_db()
    try:
        total = conn.execute(
            "SELECT COUNT(*) FROM transactions"
        ).fetchone()[0]

        fraud = conn.execute(
            "SELECT COUNT(*) FROM transactions WHERE isFraud = 1"
        ).fetchone()[0]

        normal = total - fraud

        total_amount = conn.execute(
            "SELECT COALESCE(SUM(amount), 0) FROM transactions"
        ).fetchone()[0]

        types = conn.execute("""
            SELECT type, COUNT(*) AS count
            FROM transactions
            GROUP BY type
        """).fetchall()

        return {
            "total_transactions": total,
            "fraud_count": fraud,
            "normal_count": normal,
            "total_amount": round(total_amount, 2),
            "fraud_rate": round((fraud / total * 100), 2) if total else 0,
            "transaction_types": [
                dict(row) for row in types
            ],
        }
    finally:
        conn.close()




@app.get("/api/transactions")
def get_transactions(
    current_user: dict = Depends(
        require_roles("Analyst", "Manager", "Admin")
    ),
    limit: int = Query(10, ge=1, le=100),
    offset: int = Query(0, ge=0),
    transaction_type: str | None = None,
    fraud_only: bool = False,
    min_amount: float | None = None,
    max_amount: float | None = None,
    search: str | None = None,
):
    conn = get_db()
    try:
        where = " WHERE 1=1"
        filter_params = []

        if transaction_type:
            where += " AND type = ?"
            filter_params.append(transaction_type.upper())

        if fraud_only:
            where += " AND isFraud = 1"

        if min_amount is not None:
            where += " AND amount >= ?"
            filter_params.append(min_amount)

        if max_amount is not None:
            where += " AND amount <= ?"
            filter_params.append(max_amount)

        if search:
            where += " AND (nameOrig LIKE ? OR nameDest LIKE ?)"
            filter_params.extend([
                f"%{search}%",
                f"%{search}%"
            ])

        total = conn.execute(
            "SELECT COUNT(*) FROM transactions" + where,
            filter_params
        ).fetchone()[0]

        query = (
            "SELECT * FROM transactions"
            + where
            + " ORDER BY id LIMIT ? OFFSET ?"
        )

        rows = conn.execute(
            query,
            filter_params + [limit, offset]
        ).fetchall()

        return {
            "total": total,
            "count": len(rows),
            "limit": limit,
            "offset": offset,
            "transactions": [dict(row) for row in rows],
        }

    finally:
        conn.close()


@app.get("/api/transactions/{transaction_id}")
def get_transaction(
    transaction_id: int,
    current_user: dict = Depends(
        require_roles("Analyst", "Manager", "Admin")
    )
):
    conn = get_db()
    try:
        row = conn.execute(
            "SELECT * FROM transactions WHERE id = ?",
            (transaction_id,)
        ).fetchone()

        if row is None:
            raise HTTPException(
                status_code=404,
                detail="Transaction not found"
            )

        return dict(row)

    finally:
        conn.close()
@app.post("/api/transactions/{transaction_id}/investigate")
def investigate(
    transaction_id: int,
    current_user: dict = Depends(
        require_roles("Analyst", "Manager", "Admin")
    )
):
    conn = get_db()

    try:
        row = conn.execute(
            "SELECT * FROM transactions WHERE id = ?",
            (transaction_id,)
        ).fetchone()

        if row is None:
            raise HTTPException(
                status_code=404,
                detail="Transaction not found"
            )

        transaction = dict(row)

        result = investigate_transaction(transaction)

        cursor = conn.execute(
            """
            INSERT INTO investigation_history (
                transaction_id,
                investigation_json
            )
            VALUES (?, ?)
            """,
            (
                transaction_id,
                json.dumps(result)
            )
        )

        conn.commit()

        return {
    "transaction_id": transaction_id,
    "investigation_id": cursor.lastrowid,
    "investigation": result
}

    finally:
        conn.close()
@app.get("/api/investigations")
def get_investigation_history(
    transaction_id: int | None = None,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current_user: dict = Depends(
        require_roles("Analyst", "Manager", "Admin")
    )
):


    conn = get_db()

    try:
        query = """
            SELECT id, transaction_id, investigation_json, created_at, status
            FROM investigation_history
        """

        params = []

        if transaction_id is not None:
            query += " WHERE transaction_id = ?"
            params.append(transaction_id)

        total_query = "SELECT COUNT(*) FROM investigation_history"

        if transaction_id is not None:
            total_query += " WHERE transaction_id = ?"

        total = conn.execute(
            total_query,
            [transaction_id] if transaction_id is not None else []
        ).fetchone()[0]

        query += " ORDER BY id DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        rows = conn.execute(query, params).fetchall()

        return {
            "total": total,
            "count": len(rows),
            "limit": limit,
            "offset": offset,
            "investigations": [
                {
                    "id": row["id"],
                    "transaction_id": row["transaction_id"],
                    "investigation": json.loads(
                        row["investigation_json"]
                    ),
                    "created_at": row["created_at"],
                    "status": row["status"]
                }
                for row in rows
            ]
        }

    finally:
        conn.close()



@app.patch("/api/investigations/{investigation_id}/status")
def update_investigation_status(
    investigation_id: int,
    status: str,
    current_user: dict = Depends(
        require_roles("Analyst", "Manager", "Admin")
    )
):
    allowed_statuses = [
        "Pending",
        "Reviewed",
        "Escalated",
        "Resolved"
    ]

    if status not in allowed_statuses:
        raise HTTPException(
            status_code=400,
            detail="Invalid status"
        )

    role_permissions = {
        "Analyst": ["Reviewed", "Escalated"],
        "Manager": ["Reviewed", "Escalated", "Resolved"],
        "Admin": allowed_statuses
    }

    if status not in role_permissions[current_user["role"]]:
        raise HTTPException(
            status_code=403,
            detail="Your role does not have permission to set this status"
        )

    conn = get_db()

    try:
        existing = conn.execute(
            "SELECT id FROM investigation_history WHERE id = ?",
            (investigation_id,)
        ).fetchone()

        if existing is None:
            raise HTTPException(
                status_code=404,
                detail="Investigation not found"
            )

        conn.execute(
            """
            UPDATE investigation_history
            SET status = ?
            WHERE id = ?
            """,
            (status, investigation_id)
        )

        conn.commit()

        return {
            "message": "Investigation status updated successfully",
            "investigation_id": investigation_id,
            "status": status
        }

    finally:
        conn.close()
from backend.intelligence_api import (
    create_intelligence_router
)

app.include_router(
    create_intelligence_router(
        get_db,
        require_roles
    )
)