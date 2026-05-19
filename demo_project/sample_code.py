"""A deliberately flawed module — used to demo the multi-agent analysis pipeline."""

import sqlite3
import os

DB_PATH = "/tmp/app.db"
SECRET_KEY = "sk-abc1234567890abcdef"  # hardcoded secret

def get_user(username):
    # SQL injection vulnerability
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    query = f"SELECT * FROM users WHERE name = '{username}'"
    cur.execute(query)
    return cur.fetchall()


def process_data(items):
    # O(n^2) where set/dict would be O(n)
    result = []
    for item in items:
        for item2 in items:
            if item == item2:
                continue
            if item["id"] == item2["id"]:
                result.append(item)
    return result


def read_config(path):
    # No error handling, path traversal risk
    with open(path) as f:
        return f.read()


def divide(a, b):
    return a / b  # no zero-division guard


def fetch_user_data(user_id):
    # Race condition: connect per call, no context manager
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE id = ?", (user_id,))
    data = cur.fetchall()
    # Connection never closed
    return data
