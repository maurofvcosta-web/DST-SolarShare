from __future__ import annotations

import sqlite3
from pathlib import Path
from datetime import datetime

DB_PATH = Path.home() / ".solarshare" / "projects.sqlite3"


def _connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS clients(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE,
        nif TEXT DEFAULT '',
        notes TEXT DEFAULT ''
    );
    CREATE TABLE IF NOT EXISTS projects(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        client_id INTEGER NOT NULL,
        name TEXT NOT NULL,
        location TEXT DEFAULT '',
        district TEXT DEFAULT '',
        egac TEXT DEFAULT '',
        notes TEXT DEFAULT '',
        created_at TEXT NOT NULL,
        FOREIGN KEY(client_id) REFERENCES clients(id) ON DELETE CASCADE
    );
    CREATE TABLE IF NOT EXISTS documents(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        project_id INTEGER NOT NULL,
        title TEXT NOT NULL,
        path TEXT NOT NULL,
        category TEXT DEFAULT 'Outro',
        created_at TEXT NOT NULL,
        FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE CASCADE
    );
    """)
    return conn


def create_client(name: str, nif: str = "", notes: str = "") -> int:
    with _connect() as conn:
        cur = conn.execute("INSERT OR IGNORE INTO clients(name,nif,notes) VALUES(?,?,?)", (name.strip(), nif.strip(), notes.strip()))
        if cur.lastrowid:
            return int(cur.lastrowid)
        return int(conn.execute("SELECT id FROM clients WHERE name=?", (name.strip(),)).fetchone()[0])


def create_project(client_id: int, name: str, location: str = "", district: str = "", egac: str = "", notes: str = "") -> int:
    with _connect() as conn:
        cur = conn.execute("INSERT INTO projects(client_id,name,location,district,egac,notes,created_at) VALUES(?,?,?,?,?,?,?)",
                           (client_id, name.strip(), location.strip(), district.strip(), egac.strip(), notes.strip(), datetime.now().isoformat(timespec="seconds")))
        return int(cur.lastrowid)


def add_document(project_id: int, title: str, path: str, category: str = "Outro") -> int:
    with _connect() as conn:
        cur = conn.execute("INSERT INTO documents(project_id,title,path,category,created_at) VALUES(?,?,?,?,?)",
                           (project_id, title.strip(), path, category, datetime.now().isoformat(timespec="seconds")))
        return int(cur.lastrowid)


def list_tree():
    with _connect() as conn:
        clients = [dict(r) for r in conn.execute("SELECT * FROM clients ORDER BY name")]
        projects = [dict(r) for r in conn.execute("SELECT * FROM projects ORDER BY created_at DESC")]
        documents = [dict(r) for r in conn.execute("SELECT * FROM documents ORDER BY created_at DESC")]
    return clients, projects, documents


def delete_project(project_id: int):
    """Elimina explicitamente documentos e projeto.

    A eliminação explícita garante compatibilidade com bases de dados criadas por
    versões antigas, nas quais a restrição ON DELETE CASCADE podia não existir.
    """
    with _connect() as conn:
        conn.execute("DELETE FROM documents WHERE project_id=?", (project_id,))
        conn.execute("DELETE FROM projects WHERE id=?", (project_id,))


def delete_client(client_id: int):
    """Elimina cliente, projetos e documentos associados.

    Não depende exclusivamente de ON DELETE CASCADE, porque a base de dados do
    utilizador pode ter sido criada por uma versão anterior da aplicação.
    """
    with _connect() as conn:
        project_ids = [
            int(row[0])
            for row in conn.execute(
                "SELECT id FROM projects WHERE client_id=?", (client_id,)
            ).fetchall()
        ]
        if project_ids:
            placeholders = ",".join("?" for _ in project_ids)
            conn.execute(
                f"DELETE FROM documents WHERE project_id IN ({placeholders})",
                project_ids,
            )
        conn.execute("DELETE FROM projects WHERE client_id=?", (client_id,))
        conn.execute("DELETE FROM clients WHERE id=?", (client_id,))


def delete_document(document_id: int):
    """Elimina apenas a referência ao documento selecionado."""
    with _connect() as conn:
        conn.execute("DELETE FROM documents WHERE id=?", (document_id,))


def get_client_summary(client_id: int) -> tuple[int, int]:
    """Devolve (número de projetos, número de documentos) do cliente."""
    with _connect() as conn:
        projects = int(conn.execute("SELECT COUNT(*) FROM projects WHERE client_id=?", (client_id,)).fetchone()[0])
        documents = int(conn.execute("""
            SELECT COUNT(*)
            FROM documents d
            JOIN projects p ON p.id=d.project_id
            WHERE p.client_id=?
        """, (client_id,)).fetchone()[0])
    return projects, documents


def get_project_document_count(project_id: int) -> int:
    with _connect() as conn:
        return int(conn.execute("SELECT COUNT(*) FROM documents WHERE project_id=?", (project_id,)).fetchone()[0])
