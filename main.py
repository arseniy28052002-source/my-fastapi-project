from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from typing import Optional, List
import sqlite3

# Отключение стандартного Swagger'а, чтоб адрес /docs показывал справку. 
app = FastAPI(docs_url=None, redoc_url=None)

DB_PATH = "todo.db"


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Перед запуском автоматическое создание таблицы на случай, если её нет."""
    conn = get_conn()
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            completed INTEGER NOT NULL DEFAULT 0
        )
        """
    )
    conn.commit()
    conn.close()


init_db()


# ---------- Модели ----------
class ItemCreate(BaseModel):
    title: str
    description: Optional[str] = None
    completed: bool = False


class ItemUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    completed: Optional[bool] = None


class Item(ItemCreate):
    id: int


def row_to_dict(row) -> dict:
    return {
        "id": row["id"],
        "title": row["title"],
        "description": row["description"],
        "completed": bool(row["completed"]),
    }


# ---------- Эндпоинты ----------
@app.post("/items", status_code=201)
def create_item(item: ItemCreate):
    conn = get_conn()
    cur = conn.execute(
        "INSERT INTO items (title, description, completed) VALUES (?, ?, ?)",
        (item.title, item.description, int(item.completed)),
    )
    conn.commit()
    item_id = cur.lastrowid
    row = conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
    conn.close()
    return row_to_dict(row)


@app.get("/items", response_model=List[Item])
def list_items():
    conn = get_conn()
    rows = conn.execute("SELECT * FROM items").fetchall()
    conn.close()
    return [row_to_dict(r) for r in rows]


@app.get("/items/{item_id}")
def get_item(item_id: int):
    conn = get_conn()
    row = conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
    conn.close()
    if row is None:
        raise HTTPException(status_code=404, detail="Задача не найдена")
    return row_to_dict(row)


@app.put("/items/{item_id}")
def update_item(item_id: int, patch: ItemUpdate):
    conn = get_conn()
    row = conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
    if row is None:
        conn.close()
        raise HTTPException(status_code=404, detail="Задача не найдена")
    data = row_to_dict(row)
    if patch.title is not None:
        data["title"] = patch.title
    if patch.description is not None:
        data["description"] = patch.description
    if patch.completed is not None:
        data["completed"] = patch.completed
    conn.execute(
        "UPDATE items SET title = ?, description = ?, completed = ? WHERE id = ?",
        (data["title"], data["description"], int(data["completed"]), item_id),
    )
    conn.commit()
    conn.close()
    data["id"] = item_id
    return data


@app.delete("/items/{item_id}", status_code=204)
def delete_item(item_id: int):
    conn = get_conn()
    cur = conn.execute("DELETE FROM items WHERE id = ?", (item_id,))
    conn.commit()
    conn.close()
    if cur.rowcount == 0:
        raise HTTPException(status_code=404, detail="Задача не найдена")
    return None


# ---------- Справка /docs ----------
DOCS_HTML = """<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8">
<title>ToDo-сервис</title>
<style>
  body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif; color: #111; margin: 32px; line-height: 1.6; font-size: 17px; }
  .title { font-size: 26px; margin-bottom: 16px; }
  .num { margin-left: 24px; margin-top: 12px; }
  ul { margin: 8px 0 8px 48px; padding: 0; }
  li { margin: 4px 0; }
</style>
</head>
<body>
  <div class="title">ToDo-сервис:</div>
  <div class="num">1. Эндпоинты:</div>
  <ul>
    <li>POST /items: создание задачи (title, description?, completed=false).</li>
    <li>GET /items: получение списка всех задач.</li>
    <li>GET /items/{item_id}: получение задачи по ID.</li>
    <li>PUT /items/{item_id}: обновление задачи по ID.</li>
    <li>DELETE /items/{item_id}: удаление задачи.</li>
  </ul>
  <div class="num">2. Все операции должны работать с базой SQLite.</div>
  <div class="num">3. Перед запуском автоматически создаётся таблица, если она не существует.</div>
</body>
</html>"""


@app.get("/docs", response_class=HTMLResponse, include_in_schema=False)
def custom_docs():
    return DOCS_HTML
