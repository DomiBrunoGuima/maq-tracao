from pydantic import BaseModel, Field, field_validator, model_validator
from typing import Optional, List, Any, Dict
from datetime import datetime
import re


class EnsaioSummary(BaseModel):
    id: int
    nome: str
    filename: str
    data_ensaio: str
    num_amostras: int
    forca_max_N: float
    tensao_max_MPa: float
    created_at: datetime
    cliente_id: Optional[int] = None
    cliente_nome: str = ""
    amostra: str = ""
    norma: str = ""
    operador: str = ""
    usuario_nome: str = ""   # usuário logado que iniciou o ensaio

    model_config = {"from_attributes": True}


class EnsaioDetail(EnsaioSummary):
    metadata_version: str
    metadata_equipment_id: str
    metadata_code: str
    alonga_ruptura_pct: float
    tempo_ruptura_s: float
    observacoes: str = ""
    setup: Dict[str, Any] = {}


class EnsaioUpdate(BaseModel):
    """Edição do cadastro do teste (campos ausentes não são alterados)."""
    nome: Optional[str] = None
    cliente_id: Optional[int] = None
    amostra: Optional[str] = None
    norma: Optional[str] = None
    operador: Optional[str] = None
    observacoes: Optional[str] = None
    limpar_cliente: bool = False


class ClienteIn(BaseModel):
    nome: str
    documento: str = ""
    contato: str = ""
    email: str = ""
    telefone: str = ""
    endereco: str = ""
    bairro: str = ""
    cidade_uf: str = ""
    cep: str = ""
    observacoes: str = ""


class Cliente(ClienteIn):
    id: int
    created_at: datetime
    num_ensaios: int = 0
    num_relatorios: int = 0

    model_config = {"from_attributes": True}


class RelatorioSummary(BaseModel):
    id: int
    ensaio_id: Optional[int] = None
    tipo: str = "tracao"
    cliente_id: Optional[int] = None
    numero: str = ""
    titulo: str = ""
    cliente_nome: str = ""
    usuario_nome: str = ""   # quem gerou
    created_at: datetime


class KPIs(BaseModel):
    forca_max_N: float
    forca_max_kN: float
    tensao_max_MPa: float
    modulo_elasticidade_MPa: float
    modulo_elasticidade_GPa: float
    alonga_ruptura_pct: float
    deslocamento_max_mm: float
    tempo_ruptura_s: float
    taxa_carregamento_N_s: float
    rigidez_N_mm: float
    energia_J: float
    tensao_escoamento_MPa: Optional[float] = None
    cv_modulo: float


class EnsaioFlexaoSummary(BaseModel):
    id: int
    nome: str
    filename: str
    data_ensaio: str
    num_amostras: int
    forca_max_N: float
    tensao_flexao_max_MPa: float
    modulo_flexao_MPa: float
    created_at: datetime
    cliente_id: Optional[int] = None
    cliente_nome: str = ""
    amostra: str = ""
    norma: str = ""
    operador: str = ""
    usuario_nome: str = ""   # usuário logado que iniciou o ensaio

    model_config = {"from_attributes": True}


class EnsaioFlexaoDetail(EnsaioFlexaoSummary):
    metadata_version: str
    metadata_equipment_id: str
    metadata_code: str
    deflexao_max_mm: float
    tempo_ensaio_s: float
    largura_mm: float
    espessura_mm: float
    span_mm: float
    observacoes: str = ""


class KPIsFlexao(BaseModel):
    forca_max_N: float
    forca_max_kN: float
    tensao_flexao_max_MPa: float
    resistencia_flexao_MPa: float
    modulo_flexao_MPa: float
    modulo_flexao_GPa: float
    modulo_regressao_MPa: Optional[float] = None
    modulo_cordal_MPa: Optional[float] = None
    deflexao_max_mm: float
    deflexao_pico_mm: float
    deform_flexao_max_pct: float
    tempo_ensaio_s: float
    tempo_pico_s: float
    rigidez_N_mm: float
    taxa_carregamento_N_s: float
    energia_J: float
    tensao_escoamento_MPa: Optional[float] = None
    cv_modulo: float
    norma: str
    largura_mm: Optional[float] = None
    espessura_mm: Optional[float] = None
    span_mm: Optional[float] = None


class FlexaoControlStartRequest(BaseModel):
    sentido: str = "baixo"             # cutelo desce sobre o corpo de prova
    velocidade: Optional[float] = None
    deslocamento: Optional[float] = None    # deflexão-alvo (mm)
    limite_forca: Optional[float] = None
    largura_mm: Optional[float] = None
    espessura_mm: Optional[float] = None
    span_mm: Optional[float] = None
    norma: Optional[str] = None
    cliente_id: Optional[int] = None
    amostra: str = ""
    operador: str = ""


class IHMRegister(BaseModel):
    name: str
    address: int = 0
    # Dispositivo Delta como aparece no ISPSoft/DOPSoft (ex.: "D412", "M5", "X0").
    # Quando preenchido, o endereço Modbus é calculado a partir dele (ver plc_family)
    # e o campo address é ignorado.
    device: str = ""
    # Registrador de origem no CLP (ex.: "D600", "M9"), só para referência: quando a
    # conexão é pela IHM, o endereço Modbus usado é o da tabela da IHM (address).
    clp_ref: str = ""
    description: str = ""
    # "coil" | "input" | "uint16" | "decimal" | "int32" | "decimal32" | "float32"
    data_type: str = "uint16"
    scale: float = 1.0          # multiplica sempre: leitura = bruto × escala; escrita = valor × escala
    role: str = ""              # papel no controle (iniciar, parar, sentido_cima, limite_forca, ...)
    writable: bool = False      # se o software pode escrever neste registrador
    # Ordem das palavras em tipos de 32 bits: "big" (ABCD, palavra alta 1º, padrão)
    # ou "little" (CDAB, palavra baixa 1º — comum em CLP Mitsubishi/registradores D)
    word_order: str = "big"


class ParametrosIHM(BaseModel):
    id: int
    ensaio_filename: str
    captured_at: datetime
    ihm_ip: str
    params: dict

    model_config = {"from_attributes": True}


class ConfigModel(BaseModel):
    watch_directory: str
    auto_load: bool = True
    refresh_interval_s: int = 5
    ihm_ip: str = ""
    ihm_port: int = 502
    ihm_timeout: int = 3
    ihm_registers: List[IHMRegister] = []
    ftp_port: int = 21
    ftp_user: str = ""
    ftp_password: str = ""
    ftp_remote_dir: str = "/"
    ftp_remote_filename: str = ""
    realtime_interval_ms: int = 100
    realtime_bit_name: str = "teste_ativo_bit"
    realtime_stop_bit_name: str = "teste_parada_bit"
    realtime_forca_name: str = "forca_atual"
    realtime_deslocamento_name: str = "deslocamento_atual"
    # ── Conexão e controle direto do CLP (substitui a IHM) ──────────────────
    clp_ip: str = ""            # se vazio, faz fallback para ihm_ip
    clp_port: int = 502
    clp_timeout: int = 3
    # Família do CLP Delta, usada para converter "device" (D/M/X/Y) em endereço Modbus
    # Força nos registradores do CLP/IHM em kgf: o software converte para N na
    # leitura (e o limite de força de N para kgf na escrita)
    forca_clp_kgf: bool = True
    plc_family: str = "dvp"     # "dvp" | "direto" | "as"
    control_registers: List[IHMRegister] = []
    control_pulse_ms: int = 300  # duração do pulso em coils de comando (iniciar/parar)
    area_seccao_mm2: float = 0.0       # default do setup; sobrescrito por ensaio
    comprimento_inicial_mm: float = 0.0
    # ── Flexão (3 pontos) — registradores e geometria default do setup ──────
    flexao_registers: List[IHMRegister] = []
    # Papéis em que a flexão usa o registrador próprio (flexao_registers) em vez do da tração
    flexao_separados: List[str] = []
    flexao_largura_mm: float = 0.0
    flexao_espessura_mm: float = 0.0
    flexao_span_mm: float = 0.0
    flexao_norma: str = "ISO 178"
    # Máquina sem dispositivo de flexão: some o botão/lista e o backend recusa iniciar
    flexao_habilitada: bool = True
    # ── Simulador: gera valores plausíveis sem IHM/máquina real ─────────────
    simulator_enabled: bool = False
    # ── Backup automático numa pasta sincronizada (Google Drive, OneDrive...) ─
    backup_ativo: bool = False
    backup_dir: str = ""
    backup_intervalo_h: float = 24.0
    backup_manter: int = 30
    # ── Proteção de sobrecarga da célula de carga ──────────────────────────
    sobrecarga_ativa: bool = False
    sobrecarga_limite_kgf: float = 0.0   # 0 = desligado; força em módulo ≥ limite → pulso de parada


class ControlStartRequest(BaseModel):
    sentido: str = "cima"              # "cima" | "baixo"
    velocidade: Optional[float] = None
    deslocamento: Optional[float] = None
    limite_forca: Optional[float] = None
    area_seccao: Optional[float] = None
    comprimento_inicial: Optional[float] = None
    # Cadastro do teste: vai automaticamente para o ensaio gravado
    cliente_id: Optional[int] = None
    amostra: str = ""
    norma: str = ""
    operador: str = ""


class ControlSetpointsRequest(BaseModel):
    sentido: Optional[str] = None      # "cima" | "baixo" | None (não altera)
    velocidade: Optional[float] = None
    deslocamento: Optional[float] = None
    limite_forca: Optional[float] = None


class RegisterProbeRequest(BaseModel):
    """Teste isolado de um registrador, sem depender do mapa de controle salvo."""
    address: int = 0
    device: str = ""                    # ex.: "D600" — se preenchido, substitui address
    data_type: str = "float32"          # coil|input|uint16|decimal|int32|decimal32|float32
    scale: float = 1.0
    word_order: str = "big"             # big|little (tipos de 32 bits)
    direction: str = "read"             # "read" (entrada) | "write" (saída)
    value: Optional[float] = None       # obrigatório quando direction == "write"
    name: str = ""


class ControlStatus(BaseModel):
    online: bool = False
    forca_atual: Optional[float] = None
    deslocamento_atual: Optional[float] = None
    material_integro: Optional[bool] = None
    ruptura: Optional[bool] = None
    ativo: Optional[bool] = None
    # Valores calculados pelo CLP (tela "Ensaio de Tração" da IHM)
    forca_maxima: Optional[float] = None
    tensao_maxima: Optional[float] = None
    deslocamento_maximo: Optional[float] = None
    # Entradas de segurança (X0/X1/X2)
    emergencia: Optional[bool] = None
    limite_superior: Optional[bool] = None
    limite_inferior: Optional[bool] = None
    # Estado do alarme de sobrecarga (backend/sobrecarga.py)
    sobrecarga: Optional[dict] = None


class DadosEmpresa(BaseModel):
    nome: str = ""
    endereco: str = ""
    telefone: str = ""
    email: str = ""
    site: str = ""
    numero_relatorio: str = ""
    logo_data_url: str = ""   # data URL completo (data:image/...;base64,...)

class DadosCliente(BaseModel):
    nome: str = ""
    pv: str = ""   # Pedido de Venda (antes "os", Ordem de Serviço)
    contato: str = ""
    email_cliente: str = ""
    telefone_cliente: str = ""
    endereco: str = ""
    bairro: str = ""
    cidade_uf: str = ""
    cep: str = ""
    data_recebimento: str = ""
    periodo_realizacao: str = ""

    @model_validator(mode="before")
    @classmethod
    def _aceita_os_antiga(cls, data):
        # Versões anteriores mandavam o número como "os" (Ordem de Serviço).
        if isinstance(data, dict) and "os" in data:
            data = dict(data)
            antigo = data.pop("os")
            if not data.get("pv"):
                data["pv"] = antigo
        return data

class DadosAmostra(BaseModel):
    id_interno: str = ""
    id_cliente: str = ""
    imagem_data_url: str = ""  # data URL completo

class CondicoesEnsaio(BaseModel):
    temp_laboratorio: str = ""
    umidade_laboratorio: str = ""
    temp_ensaio: str = "Tamb"
    num_corpos_prova: str = "1"
    celula_carga: str = ""
    celula_carga_unidade: str = "kN"
    comprimento_inicial_mm: str = ""
    velocidade_ensaio: str = ""
    velocidade_ensaio_unidade: str = "mm/min"
    tipo_corpo_prova: str = ""
    distancia_garras_mm: str = ""
    extensometro: str = ""
    largura_cp_mm: str = ""
    espessura_cp_mm: str = ""
    preparacao_cp: List[str] = []
    data_realizacao: str = ""
    equipamentos: str = ""
    norma_referencia: str = "ISO 527-1:2019"
    metodo_ensaio: str = ""            # texto livre, ex.: "NBR 15561 ou NBR ISO 6259"
    certificado_calibracao: str = ""   # nº do certificado de calibração da máquina/célula

class Assinatura(BaseModel):
    nome: str = ""
    cargo: str = ""
    funcao: str = ""                   # ex.: "Executado por", "Validado por"

class Requisito(BaseModel):
    """Requisito normativo definido pelo laboratório (não fica fixo no código)."""
    propriedade: str = "tensao_max"    # tensao_max | alongamento | forca_max
    criterio: str = ">="               # ">=" (mínimo exigido) ou "<=" (máximo permitido)
    valor: str = ""
    referencia: str = ""               # norma/cláusula citada, ex.: "NBR 15561"

    @field_validator("valor", mode="before")
    @classmethod
    def _so_numero(cls, v):
        """O operador às vezes digita a unidade junto ("500%", "15 MPa", "≥ 350"). Sem
        isto o requisito era descartado no relatório e a conclusão saía "—"."""
        txt = str(v if v is not None else "").strip()
        m = re.search(r"\d+(?:[.,]\d+)?", txt.replace(" ", ""))
        return m.group(0) if m else txt

class ReportRequest(BaseModel):
    ensaio_id: int
    tipo: str = "tracao"               # "tracao" ou "flexao"
    cliente_id: Optional[int] = None   # cliente cadastrado (para salvar/buscar o relatório)
    titulo: str = ""                   # vazio = "Relatório de Ensaio de Tração/Flexão"
    # "completo" = layout antigo (tabela detalhada, comparativos); "resumido" = layout
    # pedido pela qualidade (tabela por CP com Fmax, σmax e alongamento, requisitos e
    # conclusão aprovado/reprovado). Só vale para tração.
    modelo: str = "completo"
    escopo: str = "teste"              # "teste" (um CP) ou "lote" (ensaio_id + cp_ids)
    cp_ids: List[int] = []
    # tensao_alongamento | tensao_deformacao | tensao_deslocamento | forca_deslocamento
    graficos: List[str] = []
    include_sumario: bool = False
    include_tabela_detalhada: bool = False
    include_responsabilidade: bool = True
    assinar_emissor: bool = True
    requisitos: List[Requisito] = []
    conclusao_manual: str = ""         # usada quando não há requisitos: APROVADO/REPROVADO
    # Alongamento final no relatório resumido: "menos_l0" = (d − base)/base × 100 (padrão)
    # ou "d_l0" = d/base × 100. base = distância entre garras ou L₀.
    alongamento_formula: str = "menos_l0"
    # Norma que define o modelo do relatório resumido:
    #   "NBR 15561" → Fmax, σmax, alongamento, mínimo e requisitos (≥ 350 %)
    #   "NBR 14683-1" → mesmo modelo; a tela já preenche σmax ≥ 15 MPa e alongamento ≥ 500 %
    #   "ISO 13953" → solda de topo: Fmax por CP e tipo de falha (dúctil/frágil)
    norma_relatorio: str = "NBR 15561"
    falhas: Dict[str, str] = {}        # id do ensaio → "Dúctil" | "Frágil" (ISO 13953)
    # Preenchidos pelo servidor a partir da biblioteca de normas (o que vier do
    # navegador é ignorado): "solda_topo" para o modelo dúctil/frágil e os dados da
    # norma (origem fábrica/usuário, revisão, quem criou/alterou).
    modelo_norma: str = ""
    norma_info: Dict[str, Any] = {}
    # Flags de seção
    include_empresa: bool = True
    include_cliente: bool = False
    include_amostra: bool = True
    include_objetivos: bool = False
    include_condicoes: bool = True
    include_resultados: bool = True
    include_stress_strain: bool = True
    include_graficos_adicionais: bool = False
    include_comparativo: bool = False
    comparacao_ids: List[int] = []
    include_raw_data: bool = False
    include_conclusao: bool = True
    include_observacoes_finais: bool = True
    # Dados das seções
    empresa: DadosEmpresa = Field(default_factory=DadosEmpresa)
    cliente: DadosCliente = Field(default_factory=DadosCliente)
    amostra: DadosAmostra = Field(default_factory=DadosAmostra)
    objetivos: str = ""
    condicoes: CondicoesEnsaio = Field(default_factory=CondicoesEnsaio)
    local_data: str = ""
    assinaturas: List[Assinatura] = []
    observacoes_finais: str = (
        "Os resultados aqui apresentados referem-se exclusivamente às amostras analisadas, "
        "nas condições em que foram realizados os ensaios, não sendo extensivos a quaisquer "
        "lotes, mesmo que similares.\n"
        "O laboratório não é responsável em caso de interpretação ou uso indevido que se possa "
        "fazer deste documento.\n"
        "A reprodução deste documento deve ser realizada na íntegra."
    )
    # Legado
    operator_name: str = ""
    specimen_id: str = ""
    standard: str = ""
    format: str = "html"
    observations: str = ""
