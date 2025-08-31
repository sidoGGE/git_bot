import os
from datetime import date, timedelta
from db import get_conn

FREE_DAYS = int(os.getenv("FREE_DAYS", "7"))

def ensure_user(user_id: int, username: str | None):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT id FROM users WHERE id=%s", (user_id,))
    row = cur.fetchone()
    if not row:
        cur.execute("INSERT INTO users (id, username, started_at) VALUES (%s, %s, %s)",
                    (user_id, username, date.today()))
        conn.commit()
    conn.close()

def get_status(user_id: int) -> dict:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT started_at, sub_until FROM users WHERE id=%s", (user_id,))
    row = cur.fetchone()
    conn.close()
    if not row:
        return {"on_trial": True, "trial_days_left": FREE_DAYS, "active": True, "sub_until": None}
    started_at, sub_until = row
    # Trial window
    trial_end = started_at + timedelta(days=FREE_DAYS)
    today = date.today()
    on_trial = today <= trial_end if started_at else True
    # Active if on_trial or sub_until in future
    active = on_trial or (sub_until is not None and sub_until >= today)
    trial_days_left = max(0, (trial_end - today).days) if on_trial else 0
    return {"on_trial": on_trial, "trial_days_left": trial_days_left, "active": active, "sub_until": sub_until}

def extend_subscription(user_id: int, days: int):
    conn = get_conn()
    cur = conn.cursor()
    # If sub_until is null or past, start from today
    cur.execute("SELECT sub_until FROM users WHERE id=%s", (user_id,))
    row = cur.fetchone()
    from datetime import date, timedelta
    today = date.today()
    if not row or not row[0] or row[0] < today:
        new_until = today + timedelta(days=days)
    else:
        new_until = row[0] + timedelta(days=days)
    cur.execute("UPDATE users SET sub_until=%s WHERE id=%s", (new_until, user_id))
    conn.commit()
    conn.close()
    return new_until