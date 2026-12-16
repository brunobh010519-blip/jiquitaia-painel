"""
Painel de reservas — Jiquitaia.
Rodar:  python app.py   ->  http://127.0.0.1:5000
"""
import math
import os
import random
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from flask import Flask, jsonify, render_template, request

import config

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from storage import criar_repositorio  # noqa: E402  (depois do .env)

BASE = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__)
repo = criar_repositorio(BASE)
TZ = ZoneInfo(config.FUSO_HORARIO)

# Status que ocupam lugar no teto de 70%
OCUPA_LUGAR = ("confirmado", "acomodado")


class ErroRegra(Exception):
    def __init__(self, mensagem, codigo=400):
        super().__init__(mensagem)
        self.mensagem, self.codigo = mensagem, codigo


@app.errorhandler(ErroRegra)
def _erro_regra(e):
    return jsonify({"erro": e.mensagem}), e.codigo


# --------------------------------------------------------------------------- regras

def agora():
    return datetime.now(TZ)


def ler_data(texto):
    try:
        return date.fromisoformat(texto)
    except (TypeError, ValueError):
        raise ErroRegra("Data inválida (use AAAA-MM-DD).")


def periodos_do_dia(d):
    return [p for p, cfg in config.PERIODOS.items() if d.weekday() in cfg["dias_semana"]]


def validar_dia_periodo(data_txt, periodo):
    d = ler_data(data_txt)
    if periodo not in config.PERIODOS:
        raise ErroRegra("Período inválido.")
    if periodo not in periodos_do_dia(d):
        raise ErroRegra("Domingo só tem Almoço.")
    return d


def janela_expirada(d, periodo):
    hh, mm = map(int, config.PERIODOS[periodo]["janela_fim"].split(":"))
    fim = datetime(d.year, d.month, d.day, hh, mm, tzinfo=TZ)
    return agora() > fim


def limite_lugares():
    return math.floor(config.capacidade_total() * config.TETO_RESERVA)


def lugares_ocupados(reservas, ignorar_id=None):
    return sum(r["pessoas"] for r in reservas
               if r["status"] in OCUPA_LUGAR and r["id"] != ignorar_id)


def checar_teto(reserva):
    """Impede passar do teto de 70% ao aprovar/acomodar uma reserva pendente."""
    if reserva["status"] in OCUPA_LUGAR:
        return  # já estava contada
    reservas = repo.listar(reserva["data"], reserva["periodo"])
    total = lugares_ocupados(reservas) + reserva["pessoas"]
    limite = limite_lugares()
    if total > limite:
        livres = max(limite - lugares_ocupados(reservas), 0)
        raise ErroRegra(
            f"Passa do teto de {int(config.TETO_RESERVA * 100)}%: "
            f"restam {livres} lugar(es) para reserva neste período.", 409)


def obter_ou_404(reserva_id):
    r = repo.obter(reserva_id)
    if not r:
        raise ErroRegra("Reserva não encontrada.", 404)
    return r


# --------------------------------------------------------------------------- páginas

@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/config")
def api_config():
    return jsonify({
        "periodos": config.PERIODOS,
        "saloes": config.SALOES,
        "capacidade": config.capacidade_total(),
        "limite": limite_lugares(),
        "teto": config.TETO_RESERVA,
        "hoje": agora().date().isoformat(),
        "banco": repo.nome,
    })


@app.get("/api/estado")
def api_estado():
    data_txt = request.args.get("data") or agora().date().isoformat()
    periodo = request.args.get("periodo", "almoco")
    d = ler_data(data_txt)
    disponiveis = periodos_do_dia(d)
    if periodo not in disponiveis:
        periodo = disponiveis[0]

    reservas = repo.listar(data_txt, periodo)
    expirado = janela_expirada(d, periodo)
    for r in reservas:
        # Confirmado que não chegou até o fim da janela = reserva perdida (só sinaliza).
        r["atrasada"] = expirado and r["status"] in ("pendente", "confirmado")

    fila = [r for r in reservas if r["status"] == "pendente"]
    confirmados = [r for r in reservas if r["status"] in OCUPA_LUGAR]
    mesas_ocupadas = {r["mesa"]: r for r in reservas if r["status"] in OCUPA_LUGAR and r["mesa"]}

    return jsonify({
        "data": data_txt,
        "periodo": periodo,
        "periodos_disponiveis": disponiveis,
        "janela_expirada": expirado,
        "ocupados": lugares_ocupados(reservas),
        "pendentes_pessoas": sum(r["pessoas"] for r in fila),
        "limite": limite_lugares(),
        "capacidade": config.capacidade_total(),
        "fila": fila,
        "confirmados": confirmados,
        "mesas": mesas_ocupadas,
    })


# --------------------------------------------------------------------------- reservas

@app.post("/api/reservas")
def criar_reserva():
    dados = request.get_json(force=True) or {}
    nome = (dados.get("nome") or "").strip()
    if not nome:
        raise ErroRegra("Informe o nome do cliente.")
    try:
        pessoas = int(dados.get("pessoas"))
    except (TypeError, ValueError):
        raise ErroRegra("Quantidade de pessoas inválida.")
    if not 1 <= pessoas <= 20:
        raise ErroRegra("Quantidade de pessoas deve ser entre 1 e 20.")
    periodo = dados.get("periodo")
    validar_dia_periodo(dados.get("data"), periodo)
    horario = dados.get("horario") or config.PERIODOS[periodo]["janela_inicio"]
    if horario not in config.PERIODOS[periodo]["horarios"]:
        raise ErroRegra("Horário fora da janela de reserva.")

    nova = repo.criar({
        "nome": nome, "pessoas": pessoas, "data": dados["data"], "periodo": periodo,
        "horario": horario, "telefone": (dados.get("telefone") or "").strip() or None,
        "observacao": (dados.get("observacao") or "").strip() or None,
        "status": "pendente", "origem": dados.get("origem") or "painel",
    })
    return jsonify(nova), 201


NOMES_TESTE = ["João", "Maria", "Ana", "Pedro", "Carla", "Lucas", "Fernanda", "Rafael",
               "Juliana", "Bruno", "Camila", "Marcos", "Patrícia", "Tiago", "Beatriz"]


@app.post("/api/reservas/teste")
def criar_reserva_teste():
    dados = request.get_json(force=True) or {}
    periodo = dados.get("periodo", "almoco")
    validar_dia_periodo(dados.get("data"), periodo)
    nova = repo.criar({
        "nome": f"{random.choice(NOMES_TESTE)} (teste)",
        "pessoas": random.choice([2, 2, 2, 3, 4, 4, 5, 6, 8]),
        "data": dados["data"], "periodo": periodo,
        "horario": random.choice(config.PERIODOS[periodo]["horarios"]),
        "status": "pendente", "origem": "teste",
    })
    return jsonify(nova), 201


@app.post("/api/reservas/<int:rid>/aprovar")
def aprovar(rid):
    r = obter_ou_404(rid)
    if r["status"] != "pendente":
        raise ErroRegra("Só dá para aprovar pedidos pendentes.")
    checar_teto(r)
    return jsonify(repo.atualizar(rid, {"status": "confirmado"}))


@app.post("/api/reservas/<int:rid>/acomodar")
def acomodar(rid):
    r = obter_ou_404(rid)
    if r["status"] not in ("pendente", "confirmado", "acomodado"):
        raise ErroRegra("Esta reserva não está ativa.")
    mesa_id = (request.get_json(force=True) or {}).get("mesa")
    mesa = config.mesa_por_id(mesa_id)
    if not mesa:
        raise ErroRegra("Mesa inválida.")
    maximo = mesa.get("maximo", mesa["lugares"])
    if r["pessoas"] > maximo:
        raise ErroRegra(f"{mesa['nome']} comporta no máximo {maximo} pessoas.")
    ocupante = next((o for o in repo.listar(r["data"], r["periodo"])
                     if o["mesa"] == mesa_id and o["status"] in OCUPA_LUGAR and o["id"] != rid), None)
    if ocupante:
        raise ErroRegra(f"{mesa['nome']} já está com {ocupante['nome']}.", 409)
    checar_teto(r)
    return jsonify(repo.atualizar(rid, {"status": "acomodado", "mesa": mesa_id}))


@app.post("/api/reservas/<int:rid>/liberar")
def liberar_mesa(rid):
    """Tira da mesa, mas mantém a reserva confirmada."""
    obter_ou_404(rid)
    return jsonify(repo.atualizar(rid, {"status": "confirmado", "mesa": None}))


@app.post("/api/reservas/<int:rid>/recusar")
def recusar(rid):
    r = obter_ou_404(rid)
    novo = "recusado" if r["status"] == "pendente" else "cancelado"
    return jsonify(repo.atualizar(rid, {"status": novo, "mesa": None}))


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
