"""
Configuração do restaurante Jiquitaia: turnos, teto de reservas e mapa dos salões.
"""

FUSO_HORARIO = "America/Sao_Paulo"
TETO_RESERVA = 0.70

PERIODOS = {
    "almoco": {
        "nome": "Almoço",
        "janela_inicio": "12:00",
        "janela_fim": "12:30",
        "horarios": ["12:00", "12:15", "12:30"],
        "dias_semana": [0, 1, 2, 3, 4, 5, 6],
    },
    "jantar": {
        "nome": "Jantar",
        "janela_inicio": "19:00",
        "janela_fim": "19:30",
        "horarios": ["19:00", "19:15", "19:30"],
        "dias_semana": [0, 1, 2, 3, 4, 5],
    },
}

IMAGEM_SALAO1 = "/static/img/salao1-3d.jpg"

# (x, y) = centro do tampo da mesa (zona de toque + placa com nome do cliente)
# cadeiras = coordenadas exatas de cada assento na imagem 3D limpa
SALOES = [
    {
        "id": "salao1",
        "nome": "Salão 1",
        "em_montagem": False,
        "imagem_3d": IMAGEM_SALAO1,
        "mesas": [
            {
                "id": "1", "nome": "Mesa 1", "lugares": 2, "x": 52, "y": 73,
                "cadeiras": [(49, 71), (56, 76)],
            },
            {
                "id": "2", "nome": "Mesa 2", "lugares": 2, "x": 59, "y": 65,
                "cadeiras": [(56, 62), (63, 68)],
            },
            {
                "id": "3", "nome": "Mesa 3", "lugares": 2, "x": 64, "y": 58,
                "cadeiras": [(60, 56), (68, 61)],
            },
            {
                "id": "4", "nome": "Mesa 4", "lugares": 2, "x": 68, "y": 52, "obs": "parede",
                "cadeiras": [(64, 50), (72, 54)],
            },
            {
                "id": "5", "nome": "Mesa 5", "lugares": 4, "x": 54, "y": 42,
                "cadeiras": [(51, 44), (55, 46), (53, 39), (57, 41)],
            },
            {
                "id": "6", "nome": "Mesa 6", "lugares": 6, "maximo": 8, "forma": "redonda", "x": 43, "y": 54,
                "cadeiras": [
                    (38, 53), (41, 57), (46, 57),
                    (49, 53), (46, 50), (41, 50),
                    (39, 55), (48, 55),
                ],
            },
        ],
        "referencias": [],
    },
    {
        "id": "salao2",
        "nome": "Salão 2",
        "em_montagem": True,
        "mesas": [
            {"id": "7+14", "nome": "Mesas 7 + 14", "lugares": 8, "obs": "compartilhada"},
            {"id": "8",  "nome": "Mesa 8",  "lugares": 2},
            {"id": "9",  "nome": "Mesa 9",  "lugares": 2},
            {"id": "10", "nome": "Mesa 10", "lugares": 4},
            {"id": "11", "nome": "Mesa 11", "lugares": 4},
            {"id": "12", "nome": "Mesa 12", "lugares": 2},
            {"id": "13", "nome": "Mesa 13", "lugares": 2},
        ],
        "referencias": [],
    },
    {
        "id": "salao3",
        "nome": "Salão 3",
        "em_montagem": True,
        "mesas": [
            {"id": "15-17", "nome": "Mesas 15 · 16 · 17", "lugares": 8, "obs": "varanda"},
        ],
        "referencias": [],
    },
]


def mesas_reservaveis():
    return [m for s in SALOES for m in s.get("mesas", [])]


def mesa_por_id(mesa_id):
    return next((m for m in mesas_reservaveis() if m["id"] == mesa_id), None)


def capacidade_total():
    return sum(m["lugares"] for m in mesas_reservaveis())