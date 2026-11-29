"""Biblioteca de normas: normas de fábrica travadas, normas do usuário com revisão,
auditoria, permissão e marca "configurada pelo usuário" no relatório."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi import Request
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from backend import main, usuarios  # noqa: E402
from backend.acquisition import build_ensaio_dataframe, persist_ensaio  # noqa: E402
from backend.database import AuditoriaDB, get_db  # noqa: E402

RESP_TECNICO = usuarios.Usuario(id=7, login="resp.tecnico", nome="Responsável Técnico",
                                cargo="Responsável técnico", pode_normas=True)

NORMA = {
    "codigo": "ISO 527-2 Lab XPTO", "titulo": "Tração de PP (procedimento interno)", "tipo": "tracao",
    "material": "PP", "corpo_prova": "Tipo 1A", "velocidade_mm_min": 50, "comprimento_inicial_mm": 75,
    "distancia_garras_mm": 115, "num_cps": 5, "resultados": ["forca_max", "tensao_max"],
    "requisitos": [{"propriedade": "tensao_max", "criterio": ">=", "valor": "20"}],
    "base": "ISO 527-2",
}


def _logado(u):
    def _f(request: Request) -> None:
        request.state.usuario = u
    return _f


@pytest.fixture()
def tecnico():
    main.app.dependency_overrides[main.exigir_login] = _logado(RESP_TECNICO)
    return TestClient(main.app)


def _db():
    return next(main.app.dependency_overrides[get_db]())


def _acoes():
    db = _db()
    try:
        return [(a.acao, a.detalhe) for a in db.query(AuditoriaDB).order_by(AuditoriaDB.id).all()]
    finally:
        db.close()


def _ensaio(norma: str) -> int:
    samples = [{"forca": 3000.0 * i / 60 if i < 60 else 3000.0 - 20 * (i - 60),
                "deslocamento": 0.1 * i, "elapsed_seconds": 0.1 * i} for i in range(100)]
    db = _db()
    try:
        meta, df = build_ensaio_dataframe(samples, 50.0, 100.0, filename="N1.csv")
        rec = persist_ensaio(db, meta, df, filename="N1.csv",
                             params={"area_seccao": 50.0, "comprimento_inicial": 100.0})
        rec.norma = norma
        db.commit()
        return rec.id
    finally:
        db.close()


def test_fabrica_vem_travada_e_inclui_normas_do_relatorio():
    c = TestClient(main.app)
    todas = c.get("/api/normas").json()
    cods = {n["codigo"]: n for n in todas}
    assert {"ISO 527-2", "ISO 178", "NBR 15561", "NBR 14683-1", "ISO 13953"} <= set(cods)
    assert all(n["origem"] == "fabrica" and n["travada"] for n in todas)
    assert cods["ISO 13953"]["modelo_relatorio"] == "solda_topo"
    assert cods["NBR 14683-1"]["requisitos"][0]["valor"] == "15"


def test_operador_sem_permissao_nao_cria_norma():
    c = TestClient(main.app)   # operador simulado do conftest, sem a permissão
    r = c.post("/api/normas", json=NORMA)
    assert r.status_code == 403
    main.app.dependency_overrides[main.exigir_login] = _logado(usuarios.MESTRE)
    assert c.post("/api/normas", json=NORMA).status_code == 403   # mestre só gerencia usuários
    main.app.dependency_overrides[main.exigir_login] = _logado(usuarios.DESENVOLVEDOR)
    assert c.post("/api/normas", json=NORMA).status_code == 201


def test_criar_editar_revisao_e_auditoria(tecnico):
    r = tecnico.post("/api/normas", json=NORMA)
    assert r.status_code == 201, r.text
    n = r.json()
    assert n["origem"] == "usuario" and n["revisao"] == 1 and n["criado_por"] == "resp.tecnico"
    assert n["requisitos"][0]["referencia"] == "ISO 527-2 Lab XPTO"
    assert any(x["codigo"] == NORMA["codigo"] for x in tecnico.get("/api/normas?tipo=tracao").json())

    r = tecnico.put(f"/api/normas/{n['id']}", json={**NORMA, "velocidade_mm_min": 5})
    assert r.json()["revisao"] == 2
    # Sem mudança não gera revisão
    assert tecnico.put(f"/api/normas/{n['id']}", json={**NORMA, "velocidade_mm_min": 5}).json()["revisao"] == 2

    acoes = _acoes()
    assert acoes[0][0] == "norma_criada" and "cópia de ISO 527-2" in acoes[0][1]
    assert acoes[1][0] == "norma_alterada" and "velocidade (mm/min): 50 → 5" in acoes[1][1]

    # Excluir só desativa; dá para reativar
    assert tecnico.delete(f"/api/normas/{n['id']}").status_code == 204
    assert not any(x["id"] == n["id"] for x in tecnico.get("/api/normas").json())
    assert any(x["id"] == n["id"] for x in tecnico.get("/api/normas?incluir_inativas=true").json())
    assert tecnico.put(f"/api/normas/{n['id']}", json=NORMA).status_code == 404
    assert tecnico.post(f"/api/normas/{n['id']}/reativar").json()["ativa"] is True
    assert [a for a, _ in _acoes()][-2:] == ["norma_desativada", "norma_reativada"]


def test_validacoes(tecnico):
    assert tecnico.post("/api/normas", json={**NORMA, "codigo": "iso  527-2"}).status_code == 409
    assert tecnico.post("/api/normas", json=NORMA).status_code == 201
    assert tecnico.post("/api/normas", json=NORMA).status_code == 409
    outra = {**NORMA, "codigo": "Outra"}
    assert tecnico.post("/api/normas", json={**outra, "velocidade_mm_min": -1}).status_code == 422
    assert tecnico.post("/api/normas", json={**outra, "num_cps": 0}).status_code == 422
    assert tecnico.post("/api/normas", json={**outra, "resultados": ["modulo_x"]}).status_code == 422
    assert tecnico.post("/api/normas", json={**outra, "requisitos": [
        {"propriedade": "alongamento", "criterio": ">=", "valor": "abc"}]}).status_code == 422
    # Requisito de propriedade fora dos resultados entra nos resultados
    r = tecnico.post("/api/normas", json={**outra, "resultados": ["tensao_max"], "requisitos": [
        {"propriedade": "alongamento", "criterio": ">=", "valor": "300"}]})
    assert r.json()["resultados"] == ["tensao_max", "alongamento"]
    # Flexão: sem requisitos nem modelos, só o setup
    r = tecnico.post("/api/normas", json={"codigo": "ISO 178 Lab", "tipo": "flexao", "span_mm": 64,
                                          "largura_mm": 10, "espessura_mm": 4, "requisitos": NORMA["requisitos"]})
    assert r.status_code == 201 and r.json()["requisitos"] == [] and r.json()["span_mm"] == 64


def test_relatorio_marca_norma_do_usuario(tecnico):
    n = tecnico.post("/api/normas", json=NORMA).json()
    eid = _ensaio(NORMA["codigo"])
    campos = tecnico.get(f"/api/ensaios/{eid}/campos-relatorio").json()
    assert campos["norma_relatorio"] == NORMA["codigo"]
    assert campos["condicoes"]["tipo_corpo_prova"] == "Tipo 1A"

    req = {"ensaio_id": eid, "modelo": "resumido", "norma_relatorio": NORMA["codigo"],
           "requisitos": NORMA["requisitos"], "condicoes": {"norma_referencia": NORMA["codigo"]},
           # o navegador não decide a origem da norma
           "norma_info": {"origem": "fabrica"}, "modelo_norma": "solda_topo"}
    html = tecnico.post("/api/relatorio", json=req).text
    assert "Norma configurada pelo usuário — rev. 1, criada por Responsável Técnico" in html
    assert "definidos pelo laboratório" in html and "Origem da Norma" in html
    assert "Força Máxima" in html and "Tipo de falha" not in html
    assert "foram alterados" not in html

    # Requisito mudado na tela do relatório fica registrado
    req["requisitos"] = [{"propriedade": "tensao_max", "criterio": ">=", "valor": "10"}]
    html = tecnico.post("/api/relatorio", json=req).text
    assert "foram alterados em relação aos cadastrados na norma ISO 527-2 Lab XPTO" in html

    # Norma de fábrica: sem a marca de usuário
    html = tecnico.post("/api/relatorio", json={**req, "norma_relatorio": "NBR 15561", "requisitos": [
        {"propriedade": "alongamento", "criterio": ">=", "valor": "350"}]}).text
    assert "configurada pelo usuário" not in html.split("Conclus")[-1] and "foram alterados" not in html

    # Norma de usuário com modelo solda de topo usa o modelo dúctil/frágil
    s = tecnico.post("/api/normas", json={**NORMA, "codigo": "Solda Lab", "modelo_relatorio": "solda_topo"}).json()
    assert s["resultados"] == ["forca_max"] and s["requisitos"] == []
    html = tecnico.post("/api/relatorio", json={**req, "norma_relatorio": "Solda Lab", "requisitos": []}).text
    assert "Tipo de falha" in html
    assert n["id"] != s["id"]


def test_mestre_libera_permissao_de_normas():
    main.app.dependency_overrides[main.exigir_login] = _logado(usuarios.MESTRE)
    c = TestClient(main.app)
    r = c.post("/api/usuarios", json={"login": "ana.rt", "nome": "Ana", "configura_normas": True})
    assert r.status_code == 201 and r.json()["usuario"]["configura_normas"] is True
    uid = r.json()["usuario"]["id"]
    r = c.put(f"/api/usuarios/{uid}", json={"login": "ana.rt", "nome": "Ana", "configura_normas": False})
    assert r.json()["configura_normas"] is False
    assert "não pode mais configurar normas" in _acoes()[-1][1]
