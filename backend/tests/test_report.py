"""Relatório HTML: numeração, valores ausentes e comparativo."""
from __future__ import annotations

import re
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from backend.acquisition import build_ensaio_dataframe
from backend.calculator import calculate_kpis
from backend.models import ReportRequest
from backend.report import generate_html_report


def _df(area=50.0, l0=100.0, peak=3000.0):
    samples = [
        {"forca": peak * i / 60 if i < 60 else peak - 20 * (i - 60),
         "deslocamento": 0.1 * i, "elapsed_seconds": 0.1 * i}
        for i in range(100)
    ]
    return build_ensaio_dataframe(samples, area, l0)[1]


def _req(**kw):
    base = dict(ensaio_id=1, include_graficos_adicionais=True, include_comparativo=True,
                amostra={"id_interno": "A1", "imagem_data_url": "data:image/png;base64,AAA"})
    base.update(kw)
    return ReportRequest(**base)


def test_figuras_e_tabelas_numeradas_em_sequencia():
    df = _df()
    html = generate_html_report(SimpleNamespace(nome="CP1"), df, calculate_kpis(df), _req(),
                                comparacao_series=[("CP2", _df(peak=2500.0))])
    figs = [int(n) for n in re.findall(r"<p[^>]*>Figura (\d+) –", html)]
    tabs = [int(n) for n in re.findall(r"<p[^>]*>Tabela (\d+) –", html)]
    assert figs == list(range(1, len(figs) + 1)) and len(figs) == 5
    assert tabs == list(range(1, len(tabs) + 1))


def test_kpi_ausente_nao_quebra_relatorio():
    df = _df()
    kpis = calculate_kpis(df)
    kpis["tensao_escoamento_MPa"] = None
    kpis["energia_J"] = None
    kpis["modulo_elasticidade_GPa"] = float("nan")
    html = generate_html_report(SimpleNamespace(nome="CP1"), df, kpis, _req(include_comparativo=False))
    assert ">nan<" not in html.lower()
    assert "—" in html


def test_aviso_unidades_cruas_sem_area_l0():
    df = _df(area=0, l0=0)
    html = generate_html_report(SimpleNamespace(nome="CP1"), df, calculate_kpis(df), _req())
    assert "unidades cruas" in html


def test_energia_em_joules():
    df = _df()
    # triângulo até 3000 N em 6 mm + descida até 2220 N em 9.9 mm ≈ 9 J + 10 J
    assert 15 < calculate_kpis(df)["energia_J"] < 25


def test_grafico_flexao_com_deflexao_negativa_nao_fica_em_branco():
    """A travessa desce na flexão: deflexão negativa não pode cair fora do eixo."""
    import matplotlib.pyplot as plt
    from backend.report import _eixos_a_partir_de_zero

    fig, ax = plt.subplots()
    ax.plot([0, -1, -2], [0, 5, 10])
    _eixos_a_partir_de_zero(ax)
    assert ax.get_xlim()[0] <= -2 and ax.get_ylim()[0] <= 0
    plt.close(fig)

    fig, ax = plt.subplots()
    ax.plot([0, 1, 2], [0, 5, 10])
    _eixos_a_partir_de_zero(ax)
    assert ax.get_xlim()[0] == 0 and ax.get_ylim()[0] == 0
    plt.close(fig)


# ── Modelo resumido (revisão da qualidade, nov/2026) ─────────────────────────

def _req_resumido(**kw):
    base = dict(ensaio_id=1, modelo="resumido", escopo="lote",
                graficos=["tensao_alongamento", "forca_deslocamento"],
                condicoes={"distancia_garras_mm": "200", "temp_ensaio": "", "metodo_ensaio": "NBR 15561"},
                titulo="Relatório de Resistência ao Alongamento (Tração)")
    base.update(kw)
    return ReportRequest(**base)


def _lote():
    cps = []
    for nome, peak in (("CP2", 2500.0), ("CP3", 2800.0)):
        d = _df(peak=peak)
        cps.append((nome, d, calculate_kpis(d)))
    return cps


def test_resumido_por_lote_tem_min_max_media_e_sem_sumario():
    df = _df()
    html = generate_html_report(SimpleNamespace(nome="CP1"), df, calculate_kpis(df), _req_resumido(),
                                comparacao_series=_lote())
    assert "Sumário" not in html
    assert "RESISTÊNCIA AO ALONGAMENTO" in html.upper()
    assert "Mínimo" in html and "Máximo" not in html and "Média" not in html
    assert "Método de Ensaio" in html and "NBR 15561" in html
    assert "Temperatura do Ensaio" not in html and "Célula de Carga" not in html
    assert "Número de Corpos de Prova:" in html and ">3<" in html
    assert "Módulo de Elasticidade" not in html        # tabela detalhada fica de fora
    assert "distância entre garras de 200 mm" in html
    figs = [int(n) for n in re.findall(r"<p[^>]*>Figura (\d+) –", html)]
    assert figs == [1, 2]


def test_resumido_conclusao_pelos_requisitos_do_laboratorio():
    df = _df()
    # σmax de cada CP = pico/50 mm² → 60, 50 e 56 MPa; menor = 50
    req = _req_resumido(requisitos=[{"propriedade": "tensao_max", "criterio": ">=", "valor": "45",
                                     "referencia": "NBR 15561"}])
    html = generate_html_report(SimpleNamespace(nome="CP1"), df, calculate_kpis(df), req, comparacao_series=_lote())
    assert "APROVADO" in html and "REPROVADO" not in html
    assert ">Aprovado<" in html
    req = _req_resumido(requisitos=[{"propriedade": "tensao_max", "criterio": ">=", "valor": "55"}])
    html = generate_html_report(SimpleNamespace(nome="CP1"), df, calculate_kpis(df), req, comparacao_series=_lote())
    assert "REPROVADO" in html and ">Reprovado<" in html


def test_requisito_digitado_com_unidade_ainda_conta():
    # O cliente digitou "45 MPa" / "500%" no valor: antes o requisito sumia e a conclusão saía "—"
    df = _df()
    req = _req_resumido(requisitos=[{"propriedade": "tensao_max", "criterio": ">=", "valor": "45 MPa",
                                     "referencia": "NBR 15561"}])
    html = generate_html_report(SimpleNamespace(nome="CP1"), df, calculate_kpis(df), req, comparacao_series=_lote())
    assert ">Aprovado<" in html and "APROVADO" in html


def test_alongamento_nas_duas_formas():
    df = _df()
    k = calculate_kpis(df)
    html_menos = generate_html_report(SimpleNamespace(nome="CP1"), df, k, _req_resumido(), comparacao_series=_lote())
    html_d = generate_html_report(SimpleNamespace(nome="CP1"), df, k, _req_resumido(alongamento_formula="d_l0"),
                                  comparacao_series=_lote())
    assert "Alongamento final = (d − " in html_menos
    assert "Alongamento final = d / " in html_d
    assert html_menos != html_d


def test_nbr14683_tensao_e_alongamento_minimos():
    df = _df()
    reqs = [{"propriedade": "tensao_max", "criterio": ">=", "valor": "15", "referencia": "NBR 14683-1"},
            {"propriedade": "alongamento", "criterio": ">=", "valor": "500", "referencia": "NBR 14683-1"}]
    html = generate_html_report(SimpleNamespace(nome="CP1"), df, calculate_kpis(df),
                                _req_resumido(norma_relatorio="NBR 14683-1", requisitos=reqs),
                                comparacao_series=_lote())
    # Bruno (24/12/2026): o critério/motivo não sai na conclusão; só o resultado de cada linha.
    assert "Requisito normativo" not in html and "≥ 15 MPa" not in html and "≥ 500 %" not in html
    assert "Aprovado" in html and "Reprovado" in html
    assert 'class="conclusao"' in html


def test_resumido_sem_requisito_usa_conclusao_manual_ou_omite():
    df = _df()
    html = generate_html_report(SimpleNamespace(nome="CP1"), df, calculate_kpis(df), _req_resumido(escopo="teste"))
    assert 'class="conclusao"' not in html
    html = generate_html_report(SimpleNamespace(nome="CP1"), df, calculate_kpis(df),
                                _req_resumido(escopo="teste", conclusao_manual="aprovado"))
    assert "APROVADO" in html


def test_resumido_nao_mostra_aviso_de_area_no_relatorio():
    df = _df(area=1.127)
    html = generate_html_report(SimpleNamespace(nome="CP1"), df, calculate_kpis(df), _req_resumido(escopo="teste"))
    assert 'class="aviso-area"' not in html and "Confira a área" not in html


def test_assinaturas_com_funcao_e_responsabilidade_opcional():
    df = _df()
    resp = {"emissor": {"nome": "Fulano", "login": "fulano"}, "executor": "Fulano"}
    req = _req_resumido(escopo="teste", include_responsabilidade=False, assinar_emissor=False,
                        assinaturas=[{"nome": "Inspetor", "cargo": "Qualidade", "funcao": "Executado por"},
                                     {"nome": "Supervisor", "cargo": "Qualidade", "funcao": "Validado por"}])
    html = generate_html_report(SimpleNamespace(nome="CP1"), df, calculate_kpis(df), req, responsavel=resp)
    assert "Executado por:" in html and "Validado por:" in html
    assert "Responsabilidade" not in html
    assert ">Fulano<" not in html


def test_iso13953_forca_e_tipo_de_falha_sem_minimo():
    df = _df()
    k = calculate_kpis(df); k["ensaio_id"] = 1
    lote = _lote()
    for i, cp in enumerate(lote):
        cp[2]["ensaio_id"] = 2 + i
    req = _req_resumido(norma_relatorio="ISO 13953", graficos=["forca_deslocamento"],
                        requisitos=[{"propriedade": "alongamento", "criterio": ">=", "valor": "350"}],
                        falhas={"1": "Dúctil", "2": "Dúctil", "3": "Dúctil"})
    html = generate_html_report(SimpleNamespace(nome="CP1"), df, k, req, comparacao_series=lote)
    assert "Tipo de falha" in html and html.count(">Dúctil<") == 3
    assert ">Mínimo<" not in html and "σmax (MPa)" not in html and "≥ 350" not in html
    assert "APROVADO" in html
    req.falhas["3"] = "Frágil"
    html = generate_html_report(SimpleNamespace(nome="CP1"), df, k, req, comparacao_series=lote)
    assert "REPROVADO" in html and ">Frágil<" in html
    req.falhas.pop("3")
    html = generate_html_report(SimpleNamespace(nome="CP1"), df, k, req, comparacao_series=lote)
    assert 'class="conclusao"' not in html and "1 sem classificação" in html


def test_numeracao_de_paginas_no_rodape_impresso():
    df = _df()
    html = generate_html_report(SimpleNamespace(nome="CP1"), df, calculate_kpis(df), _req_resumido(escopo="teste"))
    assert 'counter(page) " de " counter(pages)' in html
