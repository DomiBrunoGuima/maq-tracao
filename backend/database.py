from sqlalchemy import create_engine, Boolean, Column, Integer, String, Float, DateTime, Text, ForeignKey
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from datetime import datetime

DATABASE_URL = "sqlite:///./tracao.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


class EnsaioDB(Base):
    __tablename__ = "ensaios"

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String, index=True)
    filename = Column(String, unique=True, index=True)
    data_ensaio = Column(String)
    num_amostras = Column(Integer)
    forca_max_N = Column(Float)
    tensao_max_MPa = Column(Float)
    alonga_ruptura_pct = Column(Float)
    tempo_ruptura_s = Column(Float)
    metadata_version = Column(String)
    metadata_equipment_id = Column(String)
    metadata_code = Column(String)
    filepath = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)
    data_json = Column(Text)
    # Cadastro do teste (preenchido no Controle antes do ensaio ou editado depois)
    cliente_id = Column(Integer, ForeignKey("clientes.id"), nullable=True, index=True)
    amostra = Column(String, default="")
    norma = Column(String, default="")
    operador = Column(String, default="")
    observacoes = Column(Text, default="")
    # JSON com o setup usado (velocidade, deslocamento, limite de força, área, L0, sentido)
    setup_json = Column(Text, default="")
    # Usuário logado que iniciou o ensaio (auditoria). 0 = acesso mestre.
    usuario_id = Column(Integer, nullable=True, index=True)
    usuario_nome = Column(String, default="")


class EnsaioFlexaoDB(Base):
    __tablename__ = "ensaios_flexao"

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String, index=True)
    filename = Column(String, unique=True, index=True)
    data_ensaio = Column(String)
    num_amostras = Column(Integer)
    forca_max_N = Column(Float)
    tensao_flexao_max_MPa = Column(Float)
    modulo_flexao_MPa = Column(Float)
    deflexao_max_mm = Column(Float)
    tempo_ensaio_s = Column(Float)
    # Geometria do corpo de prova (flexão 3 pontos)
    largura_mm = Column(Float)
    espessura_mm = Column(Float)
    span_mm = Column(Float)
    norma = Column(String)
    metadata_version = Column(String)
    metadata_equipment_id = Column(String)
    metadata_code = Column(String)
    filepath = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)
    data_json = Column(Text)
    cliente_id = Column(Integer, ForeignKey("clientes.id"), nullable=True, index=True)
    amostra = Column(String, default="")
    operador = Column(String, default="")
    observacoes = Column(Text, default="")
    usuario_id = Column(Integer, nullable=True, index=True)
    usuario_nome = Column(String, default="")


class ParametrosIHMDB(Base):
    __tablename__ = "parametros_ihm"

    id               = Column(Integer, primary_key=True, index=True)
    ensaio_filename  = Column(String, index=True)
    captured_at      = Column(DateTime, default=datetime.utcnow)
    ihm_ip           = Column(String)
    params_json      = Column(Text)  # JSON: {name: value}


class ClienteDB(Base):
    __tablename__ = "clientes"

    id         = Column(Integer, primary_key=True, index=True)
    nome       = Column(String, index=True, nullable=False)
    documento  = Column(String, default="")   # CNPJ/CPF
    contato    = Column(String, default="")
    email      = Column(String, default="")
    telefone   = Column(String, default="")
    endereco   = Column(String, default="")
    bairro     = Column(String, default="")
    cidade_uf  = Column(String, default="")
    cep        = Column(String, default="")
    observacoes = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow)


class RelatorioDB(Base):
    """Relatório gerado: guarda o HTML final e o pedido que o gerou, para abrir de novo
    ou buscar depois sem precisar refazer."""
    __tablename__ = "relatorios"

    id           = Column(Integer, primary_key=True, index=True)
    ensaio_id    = Column(Integer, index=True)
    tipo         = Column(String, default="tracao")   # "tracao" ou "flexao": tabela do ensaio_id
    cliente_id   = Column(Integer, ForeignKey("clientes.id"), nullable=True, index=True)
    numero       = Column(String, default="")
    titulo       = Column(String, default="")
    cliente_nome = Column(String, default="")
    request_json = Column(Text, default="")
    html         = Column(Text, default="")
    created_at   = Column(DateTime, default=datetime.utcnow)
    # Quem gerou o relatório (usuário logado). 0 = acesso mestre.
    usuario_id   = Column(Integer, nullable=True, index=True)
    usuario_nome = Column(String, default="")


class UsuarioDB(Base):
    """Usuário da máquina (operador). O acesso mestre não fica aqui: é fixo no código
    (backend/usuarios.py) e não pode ser alterado nem desativado."""
    __tablename__ = "usuarios"

    id           = Column(Integer, primary_key=True, index=True)
    login        = Column(String, unique=True, index=True, nullable=False)
    nome         = Column(String, nullable=False)
    cargo        = Column(String, default="")
    registro     = Column(String, default="")   # matrícula, CREA, CRQ...
    email        = Column(String, default="")
    senha_hash   = Column(String, nullable=False)
    ativo        = Column(Boolean, default=True)
    trocar_senha = Column(Boolean, default=False)  # obriga trocar no próximo login
    created_at   = Column(DateTime, default=datetime.utcnow)
    updated_at   = Column(DateTime, default=datetime.utcnow)
    ultimo_login = Column(DateTime, nullable=True)
    # Pode criar/editar as normas do usuário (liberado pelo acesso mestre). O
    # desenvolvedor sempre pode; o mestre só gerencia usuários.
    configura_normas = Column(Boolean, default=False)
    # Perfil mestre: gerencia usuários (inclusive outros mestres) e vê a auditoria,
    # como o acesso mestre fixo. Não abre as Configurações (só o desenvolvedor).
    mestre = Column(Boolean, default=False)


class SessaoDB(Base):
    """Sessão de login. Guarda só o SHA-256 do token (o token fica no cookie)."""
    __tablename__ = "sessoes"

    token_hash = Column(String, primary_key=True)
    usuario_id = Column(Integer, index=True)       # 0 = acesso mestre
    criada_em  = Column(DateTime, default=datetime.utcnow)
    ultimo_uso = Column(DateTime, default=datetime.utcnow)
    ip         = Column(String, default="")


class NormaDB(Base):
    """Norma configurada pelo usuário (laboratório). As normas de fábrica ficam no
    código (backend/normas.py) e não podem ser alteradas. Aqui só ficam parâmetros:
    os cálculos são sempre os do sistema. Excluir só desativa (ativa=False), para os
    relatórios antigos continuarem apontando para a norma que usaram."""
    __tablename__ = "normas"

    id                     = Column(Integer, primary_key=True, index=True)
    codigo                 = Column(String, index=True, nullable=False)
    titulo                 = Column(String, default="")
    tipo                   = Column(String, default="tracao")   # "tracao" ou "flexao"
    material               = Column(String, default="")
    corpo_prova            = Column(String, default="")
    velocidade_mm_min      = Column(Float, nullable=True)
    comprimento_inicial_mm = Column(Float, nullable=True)
    distancia_garras_mm    = Column(Float, nullable=True)
    span_mm                = Column(Float, nullable=True)
    largura_mm             = Column(Float, nullable=True)
    espessura_mm           = Column(Float, nullable=True)
    num_cps                = Column(Integer, nullable=True)
    modelo_relatorio       = Column(String, default="padrao")   # "padrao" ou "solda_topo"
    resultados_json        = Column(Text, default="")           # ["tensao_max", "alongamento", ...]
    requisitos_json        = Column(Text, default="")           # [{propriedade, criterio, valor, referencia}]
    observacao             = Column(Text, default="")
    base                   = Column(String, default="")         # norma de fábrica de onde foi copiada
    revisao                = Column(Integer, default=1)
    ativa                  = Column(Boolean, default=True)
    criado_por             = Column(String, default="")         # login
    criado_por_nome        = Column(String, default="")
    criado_em              = Column(DateTime, default=datetime.utcnow)
    alterado_por           = Column(String, default="")
    alterado_por_nome      = Column(String, default="")
    alterado_em            = Column(DateTime, default=datetime.utcnow)


class AuditoriaDB(Base):
    """Registro de quem fez o quê (login, usuários, ensaios, relatórios, exclusões)."""
    __tablename__ = "auditoria"

    id         = Column(Integer, primary_key=True, index=True)
    data       = Column(DateTime, default=datetime.utcnow, index=True)
    usuario_id = Column(Integer, nullable=True, index=True)
    usuario    = Column(String, default="")   # login no momento do evento
    acao       = Column(String, index=True)
    detalhe    = Column(Text, default="")
    ip         = Column(String, default="")


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def migrate(eng=engine) -> None:
    """SQLite não ganha colunas novas com create_all: adiciona as que faltam em bancos
    criados por versões anteriores (sem perder os ensaios já gravados)."""
    from sqlalchemy import inspect, text
    insp = inspect(eng)
    with eng.begin() as conn:
        for table in Base.metadata.sorted_tables:
            if not insp.has_table(table.name):
                continue
            existing = {c["name"] for c in insp.get_columns(table.name)}
            for col in table.columns:
                if col.name in existing:
                    continue
                ddl_type = col.type.compile(dialect=eng.dialect)
                default = col.default.arg if col.default is not None and not callable(col.default.arg) else None
                sql = f'ALTER TABLE "{table.name}" ADD COLUMN "{col.name}" {ddl_type}'
                if isinstance(default, str):
                    sql += " DEFAULT '" + default.replace("'", "''") + "'"
                conn.execute(text(sql))


Base.metadata.create_all(bind=engine)
migrate()
