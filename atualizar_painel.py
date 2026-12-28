"""Atualiza o painel HTML consumindo visitas, envios, produtividade, intercorrências e faturas da API REST."""
import json
import os
import sys
import tempfile
import unicodedata
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from datetime import date, datetime, time, timedelta
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path


def trim(value):
    return " ".join(str(value if value is not None else "").split())


def normalized(value):
    decomposed = unicodedata.normalize("NFD", trim(value).upper())
    return "".join(c for c in decomposed if not unicodedata.combining(c))


def load_api_config():
    url = os.environ.get("API_URL", "https://sistema-sandbox-geral.onrender.com").rstrip("/")
    key = os.environ.get("API_KEY") or os.environ.get("API_KEY_PAINEL")
    if not key:
        for env_path in (
            Path(__file__).resolve().parent / ".env",
            Path(r"C:\Users\pmagn\OneDrive - DEEPESSOAS\PROJETOS - Bases\sistema_geral\.env"),
        ):
            if env_path.is_file():
                for line in env_path.read_text(encoding="utf-8").splitlines():
                    if line.startswith("API_KEY_PAINEL="):
                        key = line.split("=", 1)[1].strip()
                        break
            if key:
                break
    if not key:
        raise RuntimeError("Defina API_KEY_PAINEL no ambiente ou no arquivo .env.")
    return url, key


def api_get_all(base_url, api_key, path, params=None):
    deslocamento = 0
    limite = 1000
    base_params = list(params or [])
    itens = []
    while True:
        query = urllib.parse.urlencode(base_params + [("limite", limite), ("deslocamento", deslocamento)])
        req = urllib.request.Request(
            f"{base_url}{path}?{query}",
            headers={"X-API-Key": api_key, "Accept": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        itens.extend(data.get("itens", []))
        if not data.get("tem_mais"):
            break
        deslocamento += limite
    return itens


TYPES = [
    "ADESÃO REALIZADA (morador presente)", "RECUSA (morador presente)", "AGENDAMENTO",
    "IMÓVEL DEMOLIDO/ ABANDONADO/ LOTE VAZIIO", "MORADOR AUSENTE",
]
SHIPMENT_STATUSES = ["Aprovados", "Pendentes", "Reprovados", "Descadastrados"]
SHIPMENT_STATUS_IDS = {
    "CADASTRADO": 0, "ANALISE REGULARIZACAO": 1, "ANALISE": 1, "": 1, "0": 1,
    "DEVOLVIDO": 2, "DESCADASTRADO": 3, "DESCADASTRADOS": 3,
}
RETURN_REASONS = [
    ("Baixa renda na faixa 1", ("BR NA FAIXA 1",)),
    ("Comercial", ("COMERCIAL",)),
    ("Contrato encerrado", ("CONTRATO ENCERRADO",)),
    ("Fora do polígono", ("FORA DO POLIGONO", "FORA POLIGONO", "FORA DO POLIGONO/ DESCADASTRO")),
    ("UC/Medidor inexistente", ("ENDERECO INEXISTENTE", "INSTALACAO INEXISTENTE", "SEM MEDIDOR")),
]
RETURN_REASON_IDS = {alias: i for i, (_, aliases) in enumerate(RETURN_REASONS) for alias in aliases}
REASONS = [
    ("PREFERÊNCIA PELA CONDIÇÃO ATUAL, AINDA QUE IRREGULAR", "Preferência pela condição atual"),
    ("RECEIO DE ASSUMIR UM VALOR FIXO MENSAL", "Receio de assumir valor fixo mensal"),
    ("DESINTERESSE EM ADERIR AO PROJETO", "Não vê vantagens no projeto"),
    ("BAIXA CONFIANÇA EM PROGRAMAS", "Baixa confiança em programas desse tipo"),
    ("MORADOR COM FATURA MENOR", "Fatura atual menor"),
    ("NÃO QUER PARTICIPAR DO PROJETO", "Não quer participar do projeto"),
    ("DESINTERESSE EM OUVIR", "Desinteresse em ouvir a proposta"),
    ("IMÓVEL UTILIZADO PARA FINS COMERCIAIS", "Imóvel comercial"),
    ("MORADOR INFORMOU NÃO PAGAR", "Morador informou não pagar conta de luz"),
    ("MORADOR PREFERE AGUARDAR", "Prefere aguardar resultados"),
    ("IMÓVEL ASSOCIADO AO GRUPO", "Imóvel associado a grupo armado"),
    ("BAIXA CONFIAÇA NA LIGHT", "Baixa confiança na Light"),
    ("MORADOR DESEMPREGADO", "Morador desempregado"),
    ("MORADOR TER MOVIDO AÇÃO JUDICIAL", "Morador moveu ação judicial"),
    ("IMÓVEL À VENDA", "Imóvel à venda"),
    ("MORADOR PRESENTE, PORÉM NÃO QUIS ATENDER", "Morador presente sem atendimento"),
]
REASON_NAMES = [label for _, label in REASONS] + ["Outros motivos informados", "Sem motivo informado"]
TYPE_IDS = {normalized(label): i for i, label in enumerate(TYPES)}
REASON_PREFIXES = [normalized(prefix) for prefix, _ in REASONS]
CLIENT_IDS = {"NAO": 0, "SIM": 1}

ACTIVE_AGENTS = (
    "Alanda De Farias Ramos", "Ana Carolina Dos Santos Pereira", "Ana Caroline De Souza Cardoso",
    "Andreza Cardoso Da Silva", "Anna Julia Menezes Delgado", "Anna Paula Batista Rodrigues Santana Dos Santos",
    "Brenda Chagas Rodrigues", "Dayane Gomes Da Silva", "Gabrielly De Almeida Bebiano",
    "Icaro De Carvalho Omari Rubim", "Josefina Ferreira", "Marcele Almeida De Souza",
    "Nathalia Martins Souza Da Silva", "Nayara Silva Dos Santos", "Priciliane Santos Lopes",
    "Tieres Elias Roza", "Williane Gonçalves Roberto", "Yasmin Alessandra Da Silva Santos",
)
AGENT_ALIASES = {
    "ANA CAROLINE": "ANA CAROLINE DE SOUZA CARDOSO",
    "ANDREZA SILVA": "ANDREZA CARDOSO DA SILVA",
    "ANNA JULIA": "ANNA JULIA MENEZES DELGADO",
    "ANNA PAULA BATISTA": "ANNA PAULA BATISTA RODRIGUES SANTANA DOS SANTOS",
    "ANNA PAULA SANTANA": "ANNA PAULA BATISTA RODRIGUES SANTANA DOS SANTOS",
    "BRENDA": "BRENDA CHAGAS RODRIGUES",
    "BRENDA RODRIGUES": "BRENDA CHAGAS RODRIGUES",
    "ICARO RUBIM": "ICARO DE CARVALHO OMARI RUBIM",
    "MARCELE SOUZA": "MARCELE ALMEIDA DE SOUZA",
    "NATHALIA MARTINS": "NATHALIA MARTINS SOUZA DA SILVA",
    "NAYARA SANTOS": "NAYARA SILVA DOS SANTOS",
    "TIERES ROZA": "TIERES ELIAS ROZA",
}
AGENT_IDS = {normalized(name): i for i, name in enumerate(ACTIVE_AGENTS)}

PRODUCTIVITY_LABELS = {
    "inadimplentes": "Visita inadimplentes",
    "entrega_fatura": "Leitura/entrega de fatura",
    "mapeamento": "Mapeamento",
    "demanda": "Demandas de campo",
    "manifestacao": "Manifestação de campo",
    "descadastramento": "Descadastramento",
    "acompanhamento": "Visita técnica (acompanhamento)",
    "consumo": "Visita de consumo",
    "visitas_app": "Visitas app",
    "desistencia": "Desistência",
    "pagamento": "Pagamento",
}
BILLING_TARIFFS = {1: (2200, 0), 2: (6000, 3000), 3: (10000, 8000), 4: (17000, 16000)}


def active_agent_id(*names):
    name = next((normalized(v) for v in names if trim(v)), "")
    return AGENT_IDS.get(AGENT_ALIASES.get(name, name))


def area_alias(area):
    return area.removeprefix("ASRO ").removeprefix("AR COM ").removeprefix("AR ")


def unique_adhesion_visits(visits):
    first_by_property = {}
    for visit in visits:
        kind, property_id = visit[2:4]
        if kind != 0 or not property_id:
            continue
        first = first_by_property.setdefault(property_id, visit)
        if first is visit:
            continue
        if (visit[0], visit[6]) < (first[0], first[6]):
            first_by_property[property_id] = visit
            first, visit = visit, first
        first[4] |= visit[4]
        first[-1] |= visit[-1]
    return [
        visit for visit in visits
        if visit[2] != 0 or not visit[3] or first_by_property[visit[3]] is visit
    ]


def parse_minutes(duration):
    if not trim(duration):
        return None
    parts = trim(duration).split(":")
    if len(parts) in (2, 3) and all(p.isdecimal() for p in parts):
        td = timedelta(hours=int(parts[0]), minutes=int(parts[1]), seconds=int(parts[2]) if len(parts) == 3 else 0)
        return td.total_seconds() / 60
    return None


def prepare_data(base_url, api_key):
    raw_visits = api_get_all(base_url, api_key, "/api/v1/visitas_adesao")
    raw_shipments = api_get_all(base_url, api_key, "/api/v1/envio_light")
    raw_incidents = api_get_all(base_url, api_key, "/api/v1/intercorrencias")
    prod_rows = api_get_all(base_url, api_key, "/api/v1/analytics/producao_diaria")
    cadastrados_faturas = api_get_all(base_url, api_key, "/api/v1/cadastrados_faturas")

    if not raw_visits:
        raise ValueError("Nenhuma visita de adesão retornada pela API.")

    area_names = {}
    for v in raw_visits:
        area_names.setdefault(normalized(v.get("asro")), normalized(v.get("asro")) or "Sem ASRO")
    for s in raw_shipments:
        area_names.setdefault(normalized(s.get("asro")), normalized(s.get("asro")) or "Sem ASRO")
    area_aliases = {area_alias(key): key for key in area_names if key}

    incident_daily = defaultdict(lambda: [0, 0])
    for inc in raw_incidents:
        dados = inc.get("dados") or {}
        day = (dados.get("Data da ocorrência") or inc.get("data_registro") or "")[:10]
        if not day:
            continue
        area = area_aliases.get(area_alias(normalized(inc.get("asro"))), normalized(inc.get("asro")))
        if area:
            area_names.setdefault(area, area)
        mins = dados.get("Duracao_Minutos")
        if mins is None:
            mins = parse_minutes(dados.get("Duração aproximada da intercorrência (Horas:minutos)"))
        else:
            try:
                mins = float(mins)
            except (TypeError, ValueError):
                mins = None
        area_keys_tmp = sorted(area_names)
        totals = incident_daily[day, area_keys_tmp.index(area) if area in area_names else -1]
        if mins is not None and mins >= 0:
            totals[0] += mins
            totals[1] += 1

    area_keys = sorted(area_names)
    area_ids = {key: i for i, key in enumerate(area_keys)}
    productivity_area_ids = {area_alias(key): i for key, i in area_ids.items() if key}

    properties = {}
    candidates = defaultdict(list)
    data = []
    agents_by_visit = {}
    turns_by_visit = {}
    adhesion_dates = {}

    for v in raw_visits:
        code = trim(v.get("code_deep"))
        day = v.get("data_registro")
        if not code or not day:
            continue
        hour = (v.get("hora_registro") or "")[:8]
        area_id = area_ids[normalized(v.get("asro"))]
        dados = v.get("dados") or {}
        prop = dados.get("Codigo sem numero visita") or code.rsplit("-", 1)[0]
        prop_key = normalized(prop)
        prop_id = properties.setdefault(prop_key, len(properties) + 1) if prop_key else 0
        kind_id = TYPE_IDS.get(normalized(v.get("tipo_atendimento")), 5)
        reason_id = -1
        if kind_id == 1:
            normalized_reason = normalized(dados.get("MOTIVO DA RECUSA"))
            fallback = len(REASONS) if normalized_reason else len(REASONS) + 1
            reason_id = next(
                (i for i, prefix in enumerate(REASON_PREFIXES) if normalized_reason.startswith(prefix)),
                fallback,
            )
        flags = int(bool(v.get("tem_termo_adesao"))) + 2 * int(bool(v.get("tem_termo_doacao")))
        if kind_id == 0 and prop_key:
            candidates[area_id, prop_key].append((day, len(data)))
        if kind_id == 0:
            for key in (prop_key, normalized(code)):
                if key:
                    adhesion_dates[key] = min(day, adhesion_dates.get(key, day))
        visit = [day, area_id, kind_id, prop_id, flags, reason_id, hour, 0]
        data.append(visit)
        turns_by_visit[id(visit)] = {"MANHA": 0, "TARDE": 1}.get(normalized(dados.get("Turno")), -1)
        agent = active_agent_id(v.get("agente"))
        if agent is not None:
            agents_by_visit[id(visit)] = agent

    events = []
    installation_dates = {}
    faixa_por_instalacao = {}
    for s in raw_shipments:
        ship_day = s.get("data_envio")
        if not ship_day:
            continue
        area_id = area_ids[normalized(s.get("asro"))]
        shipment_code = normalized(s.get("code_deep"))
        choices = candidates[area_id, shipment_code]
        visit_day = s.get("data_registro") or ""
        inst_final = normalized(s.get("instalacao_final"))
        if visit_day and inst_final:
            installation_dates[inst_final] = min(visit_day, installation_dates.get(inst_final, visit_day))
        dados = s.get("dados") or {}
        if inst_final and dados.get("FAIXA DE ENQUADRAMENTO ESCOLHIDA PELO CLIENTE"):
            faixa_por_instalacao[inst_final] = trim(dados.get("FAIXA DE ENQUADRAMENTO ESCOLHIDA PELO CLIENTE"))
        exact = [entry for entry in choices if entry[0] == visit_day]
        match = exact or choices
        if match:
            data[match[0][1]][-1] = 1
        status_id = SHIPMENT_STATUS_IDS.get(normalized(s.get("status")), -1)
        client_id = CLIENT_IDS.get(normalized(dados.get("NOVO CLIENTE?")), 2)
        reason_id = RETURN_REASON_IDS.get(normalized(s.get("motivo_devolucao")), -1)
        property_id = data[choices[0][1]][3] if choices else 0
        shipment_property_id = properties.setdefault(shipment_code, len(properties) + 1) if shipment_code else 0
        events.append([ship_day, area_id, status_id, client_id, reason_id, property_id, shipment_property_id])

    data = unique_adhesion_visits(data)

    prod_totals = {label: Counter() for label in PRODUCTIVITY_LABELS.values()}
    agent_daily = defaultdict(lambda: [0, 0, 0, 0, 0])
    for row in prod_rows:
        tabela = row.get("tabela_origem")
        label = PRODUCTIVITY_LABELS.get(tabela)
        if not label:
            continue
        day = row.get("data_visita")
        if not day:
            continue
        area = area_alias(normalized(row.get("asro")))
        qty = int(row.get("quantidade_visitas") or 0)
        prod_totals[label][day, area] += qty
        agent = active_agent_id(row.get("agente"))
        if agent is not None:
            agent_daily[day, productivity_area_ids.get(area, -1), agent][0] += qty

    for visit in data:
        agent = agents_by_visit.get(id(visit))
        if agent is not None:
            day, area, kind = visit[:3]
            totals = agent_daily[day, area, agent]
            totals[0] += 1
            totals[1] += kind == 4
            totals[2] += kind == 1
            totals[3] += kind == 0
            totals[4] += 1

    productivity = [
        (
            label,
            [(day, productivity_area_ids.get(area, -1), count) for (day, area), count in sorted(totals.items())],
        )
        for label, totals in prod_totals.items()
    ]

    # Faturamento a partir de operacao.cadastrados_faturas
    billing = []
    installations = {}
    ordinal_by_inst = Counter()
    sorted_faturas = sorted(
        (f for f in cadastrados_faturas if (f.get("dt_mes_referencia") or "")[:7]),
        key=lambda f: (
            (f.get("dt_mes_referencia") or "")[:7],
            f.get("dt_vencimento") or ((f.get("dt_mes_referencia") or "")[:7] + "-01"),
            trim(f.get("nu_fatura")),
        ),
    )
    for f in sorted_faturas:
        inst = trim(f.get("cd_instalacao"))
        ref = (f.get("dt_mes_referencia") or "")[:7]
        due = f.get("dt_vencimento") or ref + "-01"
        customer = installations.setdefault(inst, len(installations) + 1) if inst else 0
        if inst:
            ordinal_by_inst[inst] += 1
            ordinal = ordinal_by_inst[inst]
        else:
            ordinal = 0
        amount = f.get("vl_reais_fat_liq_sem_parcel")
        billed = int((Decimal(str(amount)) * 100).quantize(Decimal(1), rounding=ROUND_HALF_UP)) if amount is not None else 0
        paid = 1 if trim(f.get("doc_pago")) or f.get("dt_primeiro_pgto") else (2 if "SEM COBRANCA" in normalized(f.get("status_fatura")) else 0)
        band = faixa_por_instalacao.get(normalized(inst), "")
        area_key = area_alias(normalized(f.get("asro")))
        billing.append((
            ref, productivity_area_ids.get(area_key, -1), band, customer, billed, due,
            paid, f.get("dt_primeiro_pgto"), None, False, 0, None,
            (f.get("data_inclusao") or "")[:7] or None, ordinal,
        ))

    return dict(
        areas=[area_names[key] for key in area_keys],
        types=TYPES + ["Outros / sem tipo informado"],
        shipmentStatuses=SHIPMENT_STATUSES,
        returnReasons=[label for label, _ in RETURN_REASONS],
        reasons=REASON_NAMES,
        visits=data,
        shipments=events,
        activeAgents=ACTIVE_AGENTS,
        agentDaily=[[*key, *totals] for key, totals in sorted(agent_daily.items())],
        fieldVisits=[],
        incidents=[[*key, *totals] for key, totals in sorted(incident_daily.items())],
        visitTurns=[turns_by_visit[id(visit)] for visit in data],
        productivity=productivity,
        billing=billing or None,
        links={"exact": len(events), "fallback": 0, "unmatched": 0, "ambiguous": 0},
    )


def refresh_html(path, payload):
    html = path.read_text(encoding="utf-8")
    prefix, separator, body = html.partition("const source = ")
    previous, end, suffix = body.partition(";\nconst $ = ")
    if not separator or not end:
        raise ValueError("O HTML não contém o bloco de dados esperado para este painel.")
    encoded = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    updated = prefix + separator + encoded + end + suffix
    if updated == html:
        return False
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=path.parent,
            prefix=".fluxo-diario-", suffix=".tmp", delete=False,
        ) as temporary:
            temporary_path = Path(temporary.name)
            temporary.write(updated)
        os.replace(temporary_path, path)
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)
    return True


def main():
    base_url, api_key = load_api_config()
    dashboard = Path(__file__).resolve().parent / "fluxo-diario-de-adesao.html"
    payload = prepare_data(base_url, api_key)
    changed = refresh_html(dashboard, payload)
    total = len(payload["visits"])
    adhesions = sum(row[2] == 0 for row in payload["visits"])
    day = max(row[0] for row in payload["visits"])
    display = lambda count: f"{count:,}".replace(",", ".")
    print("Painel atualizado via API." if changed else "O painel já está atualizado.")
    print(f"Último registro: {date.fromisoformat(day):%d/%m/%Y}")
    print(f"{display(adhesions)} adesões + {display(total - adhesions)} não adesões = {display(total)} visitas.")
    print(f"{display(len(payload['shipments']))} envios à Light.")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"Atualização interrompida. O painel anterior foi preservado.\nDetalhe: {error}", file=sys.stderr)
        sys.exit(1)
