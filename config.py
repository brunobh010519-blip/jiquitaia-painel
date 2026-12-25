# Configuração de salões, mesas, períodos e capacidade — Jiquitaia

FUSO_HORARIO = "America/Sao_Paulo"
TETO_RESERVA = 0.70  # 70% da capacidade total para reservas

PERIODOS = {
    "almoco": {
        "nome": "Almoço",
        "janela_inicio": "12:00",
        "janela_fim": "12:30",
        "horarios": ["12:00", "12:15", "12:30"],
        "dias_semana": [0, 1, 2, 3, 4, 5, 6],  # segunda a domingo
    },
    "jantar": {
        "nome": "Jantar",
        "janela_inicio": "19:00",
        "janela_fim": "19:30",
        "horarios": ["19:00", "19:15", "19:30"],
        "dias_semana": [0, 1, 2, 3, 4, 5],  # segunda a sábado (domingo não tem jantar)
    },
}

SALOES = [
    {
        "id": "salao1",
        "nome": "Salão 1",
        "imagem_3d": "/static/img/salao1-3d.jpg",
        "mesas": [
            {
                "id": "mesa1",
                "nome": "Mesa 1",
                "lugares": 2,
                "x": 51,
                "y": 69,
                "cadeiras": [
                    [47, 67],
                    [55, 71],
                ],
            },
            {
                "id": "mesa2",
                "nome": "Mesa 2",
                "lugares": 4,
                "x": 60,
                "y": 59,
                "cadeiras": [
                    [56, 57],
                    [63, 56],
                    [57, 62],
                    [64, 61],
                ],
            },
            {
                "id": "mesa3",
                "nome": "Mesa 3",
                "lugares": 2,
                "maximo": 2,
                "x": 68,
                "y": 51,
                "cadeiras": [
                    [64.5, 56],
                    [72, 59.5],
                ],
            },
            {
                "id": "mesa4",
                "nome": "Mesa 4",
                "lugares": 4,
                "maximo": 4,
                "x": 57,
                "y": 42,
                "cadeiras": [
                    [53, 39],
                    [61, 39],
                    [53, 45],
                    [61, 45],
                ],
            },
            {
                "id": "mesa5",
                "nome": "Mesa 5",
                "lugares": 2,
                "x": 74,
                "y": 43,
                "cadeiras": [
                    [71, 42],
                    [77, 45],
                ],
            },
            {
                "id": "mesa6",
                "nome": "Mesa 6",
                "lugares": 6,
                "maximo": 8,
                "x": 42,
                "y": 51,
                "cadeiras": [
                    [38, 49],
                    [42, 46],
                    [46, 48],
                    [47, 52],
                    [44, 55],
                    [39, 55],
                    [36, 52],
                    [40, 50],
                ],
            },
        ],
    },
    {
        "id": "salao2",
        "nome": "Salão 2",
        "mesas": [
            {"id": "mesa7_14", "nome": "Mesas 7 + 14", "lugares": 8},
            {"id": "mesa8", "nome": "Mesa 8", "lugares": 2},
            {"id": "mesa9", "nome": "Mesa 9", "lugares": 2},
            {"id": "mesa10", "nome": "Mesa 10", "lugares": 4},
            {"id": "mesa11", "nome": "Mesa 11", "lugares": 4},
            {"id": "mesa12", "nome": "Mesa 12", "lugares": 2},
        ],
    },
    {
        "id": "salao3",
        "nome": "Salão 3",
        "mesas": [
            {"id": "mesa15_16_17", "nome": "Mesas 15 · 16 · 17", "lugares": 8},
        ],
    },
]


def capacidade_total():
    return sum(m["lugares"] for s in SALOES for m in s["mesas"])


def mesa_por_id(mesa_id):
    """Devolve a mesa (de qualquer salão) com esse id, ou None se não existir."""
    return next((m for s in SALOES for m in s["mesas"] if m["id"] == mesa_id), None)
