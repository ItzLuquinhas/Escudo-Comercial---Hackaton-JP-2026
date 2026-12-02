"""Motor de regras do checklist (sem banco de dados, fácil de testar).

Cada regra diz, a partir do perfil, se o passo aparece. Para criar um passo novo, basta
adicionar um dicionário em RULES. Revise os textos com a Defesa Civil/Bombeiros da sua região.
"""


def _always(_b):
    return True


RULES = [
    # ---- Prioridade 1: pessoas ----
    {
        "code": "p1-liberar-equipe", "priority": 1, "when": _always,
        "title": "Defina o horário seguro e libere quem não é essencial",
        "desc": "Sua equipe tem {team_size} pessoa(s). Deixe todos chegarem em casa antes da chuva forte e dos ventos.",
    },
    {
        "code": "p1-trajeto", "priority": 1, "when": _always,
        "title": "Oriente a equipe a evitar ruas alagadas, fios caídos e marquises",
        "desc": "Escolha um trajeto seguro. Nunca atravesse água corrente, mesmo que pareça rasa.",
    },
    {
        "code": "p1-energia", "priority": 1, "when": _always,
        "title": "Desligue da tomada o que não é essencial",
        "desc": "Só mexa no quadro de energia com o piso seco e as mãos secas. Se houver água perto da instalação, não toque: ligue 193.",
    },
    # ---- Prioridade 2: bens ----
    {
        "code": "p2-vedar-agua", "priority": 2, "when": _always,
        "title": "Vede portas e frestas e limpe ralos e calhas",
        "desc": "Use sacos de areia, rodos ou barreiras nas entradas. Ralo desentupido ajuda a água a escoar.",
    },
    {
        "code": "p2-estoque-chao", "priority": 2, "when": lambda b: b.has_floor_stock,
        "title": "Eleve o estoque do chão",
        "desc": "Coloque caixas e mercadorias em paletes ou prateleiras altas, a pelo menos 30 cm do piso.",
    },
    {
        "code": "p2-freezers", "priority": 2, "when": lambda b: b.has_freezers,
        "title": "Baixe a temperatura dos freezers e mantenha as portas fechadas",
        "desc": "Quanto mais frio antes da queda de energia, mais tempo o conteúdo se conserva. Evite abrir durante o apagão.",
    },
    {
        "code": "p2-maquinas", "priority": 2, "when": lambda b: b.has_machines,
        "title": "Desconecte e proteja máquinas e fornos",
        "desc": "Tire da tomada e eleve ou cubra os equipamentos. Isso evita queima por oscilação de energia e contato com água.",
    },
    {
        "code": "p2-vitrine", "priority": 2, "when": lambda b: b.has_glass_front,
        "title": "Recolha placas e toldos e afaste as pessoas da vitrine",
        "desc": "Objetos soltos viram projéteis no vendaval e o vidro pode quebrar. Mantenha clientes e equipe longe da fachada.",
    },
    {
        "code": "p2-insumos", "priority": 2, "when": lambda b: b.sector == "alimentacao",
        "title": "Cubra e eleve insumos e alimentos",
        "desc": "Proteja ingredientes, embalagens e utensílios da água e da sujeira. Priorize os perecíveis.",
    },
    {
        "code": "p2-gondolas", "priority": 2, "when": lambda b: b.sector == "mercado",
        "title": "Suba os produtos das prateleiras mais baixas",
        "desc": "Mova mercadorias do nível do chão para prateleiras altas.",
    },
    {
        "code": "p2-pecas", "priority": 2, "when": lambda b: b.sector == "vestuario",
        "title": "Cubra e suba peças de araras e prateleiras baixas",
        "desc": "Plástico e caixas fechadas protegem o tecido contra umidade e mofo.",
    },
    {
        "code": "p2-ferramentas", "priority": 2, "when": lambda b: b.sector == "oficina",
        "title": "Proteja ferramentas elétricas, peças e veículos de clientes",
        "desc": "Eleve ferramentas e peças. Se possível, mova os veículos para um local fora de área alagável.",
    },
    {
        "code": "p2-documentos", "priority": 2, "when": _always,
        "title": "Guarde documentos, notas fiscais e dinheiro em local alto",
        "desc": "Use sacos plásticos fechados ou caixas vedadas. Facilita a retomada e a comprovação de perdas.",
    },
    {
        "code": "p2-fotos", "priority": 2, "when": _always,
        "title": "Fotografe estoque e equipamentos antes da chuva",
        "desc": "Registros prévios ajudam a comprovar perdas para seguro ou crédito emergencial.",
    },
]


def build_items(business):
    """Devolve os passos que se aplicam a este negócio, já com o texto final."""
    items = []
    for rule in RULES:
        if rule["when"](business):
            items.append(
                {
                    "code": rule["code"],
                    "priority": rule["priority"],
                    "order": len(items),
                    "title": rule["title"],
                    "description": rule["desc"].format(team_size=business.team_size),
                }
            )
    return items
