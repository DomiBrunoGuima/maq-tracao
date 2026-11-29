"""Biblioteca de normas dos ensaios.

Há dois tipos de norma:

- **De fábrica** (lista ``NORMAS`` abaixo): vêm com o sistema, validadas pela
  AUTOMATIC, e ficam travadas (ninguém edita nem apaga pela tela).
- **Do usuário** (tabela ``normas`` do banco): criadas pelo laboratório. Guardam só
  parâmetros (velocidade, dimensões do CP, nº de CPs, resultados e requisitos de
  aprovação). Os cálculos são sempre os do sistema (docs/calculos/CALCULOS.md); a
  escolha dos parâmetros conforme a norma é responsabilidade do laboratório.

Cada norma traz os parâmetros sugeridos que o software pré-preenche no Controle e
no relatório (velocidade, L0, distância entre garras, corpo de prova). São valores
de partida usuais: conferir sempre a edição vigente da norma e o material ensaiado.
"""
from __future__ import annotations

import json
from datetime import datetime

# Resultados que uma norma pode exibir/exigir no relatório resumido de tração.
# Os cálculos são fixos no sistema; a norma só escolhe quais aparecem.
RESULTADOS = {
    "forca_max": ("Força máxima", "N"),
    "tensao_max": ("Tensão máxima", "MPa"),
    "alongamento": ("Alongamento final", "%"),
}
RESULTADOS_PADRAO = ["tensao_max", "alongamento"]
MODELOS_RELATORIO = {
    "padrao": "Padrão (resultados por CP, requisitos e aprovado/reprovado)",
    "solda_topo": "Solda de topo (força máxima e falha dúctil/frágil)",
}

NORMAS: list[dict] = [
    # ── Tração ──────────────────────────────────────────────────────────────
    {
        "codigo": "ISO 527-2", "tipo": "tracao", "material": "Plásticos",
        "titulo": "Plásticos — Determinação das propriedades de tração (moldagem e extrusão)",
        "corpo_prova": "Tipo 1A (170 × 10 × 4 mm)",
        "velocidade_mm_min": 50.0, "comprimento_inicial_mm": 75.0, "distancia_garras_mm": 115.0,
        "observacao": "Módulo a 1 mm/min; resistência a 50 mm/min (ou 5 mm/min para materiais frágeis).",
    },
    {
        "codigo": "ASTM D638", "tipo": "tracao", "material": "Plásticos",
        "titulo": "Standard Test Method for Tensile Properties of Plastics",
        "corpo_prova": "Tipo I (165 × 13 × 3,2 mm)",
        "velocidade_mm_min": 5.0, "comprimento_inicial_mm": 50.0, "distancia_garras_mm": 115.0,
        "observacao": "5 mm/min para plásticos rígidos; 50 mm/min para não rígidos.",
    },
    {
        "codigo": "ABNT NBR ISO 6892-1", "tipo": "tracao", "material": "Metais",
        "titulo": "Materiais metálicos — Ensaio de tração à temperatura ambiente",
        "corpo_prova": "Proporcional (L₀ = 5,65·√S₀)",
        "velocidade_mm_min": None, "comprimento_inicial_mm": None, "distancia_garras_mm": None,
        "observacao": "Velocidade pela taxa de deformação (método A) ou de tensão (método B); L₀ depende da seção.",
    },
    {
        "codigo": "ASTM E8/E8M", "tipo": "tracao", "material": "Metais",
        "titulo": "Standard Test Methods for Tension Testing of Metallic Materials",
        "corpo_prova": "Chapa padrão (12,5 mm de largura)",
        "velocidade_mm_min": None, "comprimento_inicial_mm": 50.0, "distancia_garras_mm": None,
        "observacao": "Controle por taxa de deformação; L₀ = 50 mm para corpo de prova padrão.",
    },
    {
        "codigo": "ASTM D3039", "tipo": "tracao", "material": "Compósitos",
        "titulo": "Tensile Properties of Polymer Matrix Composite Materials",
        "corpo_prova": "250 × 25 × 2,5 mm",
        "velocidade_mm_min": 2.0, "comprimento_inicial_mm": None, "distancia_garras_mm": None,
        "observacao": "Velocidade padrão de 2 mm/min.",
    },
    {
        "codigo": "ISO 37", "tipo": "tracao", "material": "Borrachas",
        "titulo": "Borracha vulcanizada ou termoplástica — Propriedades de tensão-deformação",
        "corpo_prova": "Gravata tipo 1",
        "velocidade_mm_min": 500.0, "comprimento_inicial_mm": 25.0, "distancia_garras_mm": None,
        "observacao": "500 mm/min para tipos 1 e 2; 200 mm/min para tipos 3 e 4.",
    },
    {
        "codigo": "ASTM D412", "tipo": "tracao", "material": "Borrachas",
        "titulo": "Vulcanized Rubber and Thermoplastic Elastomers — Tension",
        "corpo_prova": "Matriz C",
        "velocidade_mm_min": 500.0, "comprimento_inicial_mm": 25.0, "distancia_garras_mm": None,
        "observacao": "Velocidade de 500 ± 50 mm/min.",
    },
    # ── Relatório resumido da qualidade (requisitos de aprovação) ──────────
    {
        "codigo": "NBR 15561", "tipo": "tracao", "material": "Tubos de PE",
        "titulo": "Tubos de polietileno (PE) para redes de água — Alongamento na ruptura",
        "corpo_prova": "",
        "velocidade_mm_min": None, "comprimento_inicial_mm": None, "distancia_garras_mm": None,
        "resultados": ["tensao_max", "alongamento"],
        "requisitos": [{"propriedade": "alongamento", "criterio": ">=", "valor": "350", "referencia": "NBR 15561"}],
        "observacao": "Requisito de alongamento na ruptura ≥ 350 %. Velocidade e corpo de prova conforme a norma do método.",
    },
    {
        "codigo": "NBR 14683-1", "tipo": "tracao", "material": "Tubos de PE",
        "titulo": "Tubos de polietileno — Determinação das propriedades de tração",
        "corpo_prova": "",
        "velocidade_mm_min": None, "comprimento_inicial_mm": None, "distancia_garras_mm": None,
        "resultados": ["tensao_max", "alongamento"],
        "requisitos": [
            {"propriedade": "tensao_max", "criterio": ">=", "valor": "15", "referencia": "NBR 14683-1"},
            {"propriedade": "alongamento", "criterio": ">=", "valor": "500", "referencia": "NBR 14683-1"},
        ],
        "observacao": "Requisitos: tensão ≥ 15 MPa e alongamento ≥ 500 %.",
    },
    {
        "codigo": "ISO 13953", "tipo": "tracao", "material": "Solda de topo (PE)",
        "titulo": "Tubos e conexões de PE — Resistência à tração e modo de falha de solda de topo",
        "corpo_prova": "",
        "velocidade_mm_min": None, "comprimento_inicial_mm": None, "distancia_garras_mm": None,
        "modelo_relatorio": "solda_topo", "resultados": ["forca_max"], "requisitos": [],
        "observacao": "Requisito: falha dúctil em todos os CPs (classificada pelo operador no relatório).",
    },
    # ── Flexão ──────────────────────────────────────────────────────────────
    {
        "codigo": "ISO 178", "tipo": "flexao", "material": "Plásticos",
        "titulo": "Plásticos — Determinação das propriedades de flexão",
        "corpo_prova": "80 × 10 × 4 mm",
        "velocidade_mm_min": 2.0, "span_mm": 64.0, "largura_mm": 10.0, "espessura_mm": 4.0,
        "observacao": "Vão L = 16·h; 2 mm/min para o corpo de prova preferencial.",
    },
    {
        "codigo": "ASTM D790", "tipo": "flexao", "material": "Plásticos",
        "titulo": "Flexural Properties of Unreinforced and Reinforced Plastics",
        "corpo_prova": "127 × 12,7 × 3,2 mm",
        "velocidade_mm_min": 1.4, "span_mm": 51.2, "largura_mm": 12.7, "espessura_mm": 3.2,
        "observacao": "Vão 16:1; velocidade R = 0,01·L²/(6·d) (procedimento A).",
    },
]


_CAMPOS_NUM = ("velocidade_mm_min", "comprimento_inicial_mm", "distancia_garras_mm",
               "span_mm", "largura_mm", "espessura_mm")


def _fabrica(n: dict) -> dict:
    """Norma de fábrica no mesmo formato das normas do usuário."""
    out = {
        "id": None, "origem": "fabrica", "travada": True, "ativa": True,
        "codigo": n["codigo"], "tipo": n["tipo"], "material": n.get("material", ""),
        "titulo": n.get("titulo", ""), "corpo_prova": n.get("corpo_prova", ""),
        "num_cps": n.get("num_cps"),
        "modelo_relatorio": n.get("modelo_relatorio", "padrao"),
        "resultados": list(n.get("resultados") or (RESULTADOS_PADRAO if n["tipo"] == "tracao" else [])),
        "requisitos": [dict(r) for r in n.get("requisitos", [])],
        "observacao": n.get("observacao", ""), "base": "", "revisao": None,
        "criado_por": "", "criado_por_nome": "", "criado_em": None,
        "alterado_por": "", "alterado_por_nome": "", "alterado_em": None,
    }
    for k in _CAMPOS_NUM:
        out[k] = n.get(k)
    return out


def _carrega_json(txt: str | None) -> list:
    try:
        v = json.loads(txt or "[]")
        return v if isinstance(v, list) else []
    except (ValueError, TypeError):
        return []


def norma_usuario_out(r) -> dict:
    """NormaDB → dict (mesmo formato das de fábrica)."""
    out = {
        "id": r.id, "origem": "usuario", "travada": False, "ativa": bool(r.ativa),
        "codigo": r.codigo, "tipo": r.tipo or "tracao", "material": r.material or "",
        "titulo": r.titulo or "", "corpo_prova": r.corpo_prova or "", "num_cps": r.num_cps,
        "modelo_relatorio": r.modelo_relatorio or "padrao",
        "resultados": _carrega_json(r.resultados_json),
        "requisitos": _carrega_json(r.requisitos_json),
        "observacao": r.observacao or "", "base": r.base or "", "revisao": r.revisao or 1,
        "criado_por": r.criado_por or "", "criado_por_nome": r.criado_por_nome or "",
        "criado_em": r.criado_em.isoformat() if isinstance(r.criado_em, datetime) else None,
        "alterado_por": r.alterado_por or "", "alterado_por_nome": r.alterado_por_nome or "",
        "alterado_em": r.alterado_em.isoformat() if isinstance(r.alterado_em, datetime) else None,
    }
    for k in _CAMPOS_NUM:
        out[k] = getattr(r, k)
    return out


def codigos_fabrica() -> set[str]:
    return {_chave(n["codigo"]) for n in NORMAS}


def _chave(codigo: str) -> str:
    return " ".join((codigo or "").split()).casefold()


def listar_normas(tipo: str | None = None, db=None, incluir_inativas: bool = False) -> list[dict]:
    """Normas de fábrica + normas do usuário (do banco, quando ``db`` vier)."""
    todas = [_fabrica(n) for n in NORMAS]
    if db is not None:
        from .database import NormaDB
        q = db.query(NormaDB)
        if not incluir_inativas:
            q = q.filter(NormaDB.ativa == True)  # noqa: E712
        todas += [norma_usuario_out(r) for r in q.order_by(NormaDB.codigo).all()]
    if tipo:
        todas = [n for n in todas if n["tipo"] == tipo]
    return todas


def buscar_norma(codigo: str, db=None) -> dict | None:
    """Norma pelo código. A de fábrica vence; entre as do usuário, a ativa (ou a
    última desativada, para relatórios de ensaios antigos)."""
    k = _chave(codigo)
    if not k:
        return None
    for n in NORMAS:
        if _chave(n["codigo"]) == k:
            return _fabrica(n)
    if db is None:
        return None
    from .database import NormaDB
    rows = [r for r in db.query(NormaDB).all() if _chave(r.codigo) == k]
    if not rows:
        return None
    rows.sort(key=lambda r: (bool(r.ativa), r.id), reverse=True)
    return norma_usuario_out(rows[0])


def _chave_requisitos(reqs) -> list[tuple]:
    out = []
    for r in reqs or []:
        g = r.get if isinstance(r, dict) else (lambda k, d="": getattr(r, k, d))
        valor = str(g("valor", "") or "").strip().replace(",", ".")
        try:
            valor = f"{float(valor):g}"
        except ValueError:
            pass
        out.append((g("propriedade", ""), g("criterio", ">="), valor))
    return sorted(out)


def requisitos_iguais(a, b) -> bool:
    """Os requisitos do relatório são os mesmos da norma? (ignora a referência)."""
    return _chave_requisitos(a) == _chave_requisitos(b)
