"""
Camada de dados. Mesma interface para SQLite (local) e Supabase.

- Se SUPABASE_URL e SUPABASE_KEY estiverem definidos (no .env), usa Supabase.
- Senão (ou se o Supabase falhar ao iniciar), usa SQLite em data/jiquitaia.db.
"""
import os
import sqlite3
from datetime import datetime, timezone

CAMPOS = ["nome", "telefone", "pessoas", "data", "periodo", "horario",
          "status", "mesa", "origem", "observacao"]

SQLITE_SCHEMA = """
CREATE TABLE IF NOT EXISTS reservas (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    nome        TEXT    NOT NULL,
    telefone    TEXT,
    pessoas     INTEGER NOT NULL CHECK (pessoas > 0),
    data        TEXT    NOT NULL,           -- AAAA-MM-DD
    periodo     TEXT    NOT NULL,           -- almoco | jantar
    horario     TEXT    NOT NULL,           -- HH:MM
    status      TEXT    NOT NULL DEFAULT 'pendente',
    mesa        TEXT,
    origem      TEXT    DEFAULT 'painel',   -- painel | teste | whatsapp (futuro)
    observacao  TEXT,
    criado_em   TEXT    NOT NULL,
    atualizado_em TEXT
);
CREATE INDEX IF NOT EXISTS idx_reservas_dia ON reservas (data, periodo);
"""


def _agora_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class SQLiteRepo:
    nome = "SQLite"

    def __init__(self, caminho):
        os.makedirs(os.path.dirname(caminho), exist_ok=True)
        self.caminho = caminho
        with self._con() as con:
            con.executescript(SQLITE_SCHEMA)

    def _con(self):
        con = sqlite3.connect(self.caminho)
        con.row_factory = sqlite3.Row
        return con

    def listar(self, data, periodo):
        with self._con() as con:
            linhas = con.execute(
                "SELECT * FROM reservas WHERE data = ? AND periodo = ? "
                "ORDER BY horario, criado_em, id",
                (data, periodo),
            ).fetchall()
        return [dict(l) for l in linhas]

    def obter(self, reserva_id):
        with self._con() as con:
            linha = con.execute("SELECT * FROM reservas WHERE id = ?", (reserva_id,)).fetchone()
        return dict(linha) if linha else None

    def criar(self, dados):
        dados = {k: dados.get(k) for k in CAMPOS}
        dados["criado_em"] = _agora_iso()
        cols = ", ".join(dados)
        marcas = ", ".join("?" for _ in dados)
        with self._con() as con:
            cur = con.execute(f"INSERT INTO reservas ({cols}) VALUES ({marcas})", list(dados.values()))
            novo_id = cur.lastrowid
        return self.obter(novo_id)

    def atualizar(self, reserva_id, dados):
        dados = {k: v for k, v in dados.items() if k in CAMPOS}
        dados["atualizado_em"] = _agora_iso()
        sets = ", ".join(f"{k} = ?" for k in dados)
        with self._con() as con:
            con.execute(f"UPDATE reservas SET {sets} WHERE id = ?", [*dados.values(), reserva_id])
        return self.obter(reserva_id)


class SupabaseRepo:
    """Fala direto com a API REST (PostgREST) do Supabase — só precisa de `requests`."""
    nome = "Supabase"

    def __init__(self, url, chave, tabela="reservas"):
        import requests
        self.http = requests.Session()
        self.base = f"{url.rstrip('/')}/rest/v1/{tabela}"
        self.http.headers.update({
            "apikey": chave,
            "Authorization": f"Bearer {chave}",
            "Content-Type": "application/json",
            "Prefer": "return=representation",
        })
        # Testa a conexão/tabela logo no início, para cair no SQLite se algo faltar.
        r = self.http.get(self.base, params={"select": "id", "limit": 1}, timeout=10)
        r.raise_for_status()

    def _ok(self, r):
        r.raise_for_status()
        return r.json()

    def listar(self, data, periodo):
        r = self.http.get(self.base, params={
            "data": f"eq.{data}", "periodo": f"eq.{periodo}",
            "order": "horario.asc,criado_em.asc,id.asc",
        }, timeout=10)
        return self._ok(r)

    def obter(self, reserva_id):
        r = self.http.get(self.base, params={"id": f"eq.{reserva_id}"}, timeout=10)
        linhas = self._ok(r)
        return linhas[0] if linhas else None

    def criar(self, dados):
        dados = {k: dados.get(k) for k in CAMPOS}
        dados["criado_em"] = _agora_iso()
        return self._ok(self.http.post(self.base, json=dados, timeout=10))[0]

    def atualizar(self, reserva_id, dados):
        dados = {k: v for k, v in dados.items() if k in CAMPOS}
        dados["atualizado_em"] = _agora_iso()
        r = self.http.patch(self.base, params={"id": f"eq.{reserva_id}"}, json=dados, timeout=10)
        return self._ok(r)[0]


def criar_repositorio(pasta_base):
    url = os.getenv("SUPABASE_URL", "").strip()
    chave = os.getenv("SUPABASE_KEY", "").strip()
    if url and chave:
        try:
            repo = SupabaseRepo(url, chave)
            print(" * Banco: Supabase")
            return repo
        except Exception as erro:  # noqa: BLE001
            print(f" * Supabase indisponível ({erro}). Usando SQLite local.")
    caminho = os.path.join(pasta_base, "data", "jiquitaia.db")
    print(f" * Banco: SQLite ({caminho})")
    return SQLiteRepo(caminho)
