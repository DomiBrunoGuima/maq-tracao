import { useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { clsx } from "clsx";
import {
  BookOpen, Copy, Eye, Lock, Pencil, Plus, RotateCcw, ShieldAlert, Trash2, X,
} from "lucide-react";
import { criarNorma, desativarNorma, editarNorma, getNormas, reativarNorma } from "../../api/client";
import { useAuth } from "../../hooks/useAuth";
import type { ModeloRelatorioNorma, Norma, NormaIn, RequisitoNorma, ResultadoNorma } from "../../types";

const inputCls =
  "w-full bg-bg border border-border rounded-lg px-3 py-2 text-sm text-white " +
  "focus:outline-none focus:border-accent transition-colors placeholder:text-muted/40 disabled:opacity-60";

const RESULTADOS: [ResultadoNorma, string, string][] = [
  ["forca_max", "Força máxima", "N"],
  ["tensao_max", "Tensão máxima", "MPa"],
  ["alongamento", "Alongamento final", "%"],
];
const ROTULO_RES = Object.fromEntries(RESULTADOS.map(([k, l, u]) => [k, { l, u }])) as
  Record<ResultadoNorma, { l: string; u: string }>;

const MODELOS: [ModeloRelatorioNorma, string][] = [
  ["padrao", "Padrão: resultados por CP, requisitos e aprovado/reprovado"],
  ["solda_topo", "Solda de topo: força máxima e falha dúctil/frágil por CP"],
];

function erroDe(err: any, padrao: string): string {
  return err?.response?.data?.detail ?? padrao;
}

function data(iso: string | null): string {
  if (!iso) return "";
  const d = new Date(/[zZ]|[+-]\d\d:\d\d$/.test(iso) ? iso : iso + "Z");
  return d.toLocaleDateString("pt-BR");
}

function num(v: number | null | undefined): string {
  return v == null ? "" : String(v).replace(".", ",");
}

function lerNum(s: string): number | null {
  const t = s.trim().replace(",", ".");
  if (!t) return null;
  const n = Number(t);
  return Number.isFinite(n) ? n : NaN;
}

function resumoRequisitos(n: Norma): string {
  if (n.tipo === "flexao") return "—";
  if (n.modelo_relatorio === "solda_topo") return "Falha dúctil em todos os CPs";
  if (!n.requisitos.length) return "—";
  return n.requisitos
    .map((r) => `${ROTULO_RES[r.propriedade]?.l ?? r.propriedade} ${r.criterio === "<=" ? "≤" : "≥"} ${r.valor} ${ROTULO_RES[r.propriedade]?.u ?? ""}`)
    .join("; ");
}

export default function NormasView() {
  const { usuario } = useAuth();
  const pode = usuario.configura_normas;
  const qc = useQueryClient();
  const [tipo, setTipo] = useState<"" | "tracao" | "flexao">("");
  const [inativas, setInativas] = useState(false);
  const [aberta, setAberta] = useState<{ norma: Norma | null; modo: "ver" | "editar" | "nova" | "duplicar" } | null>(null);
  const [erro, setErro] = useState<string | null>(null);
  const { data: normas, isLoading } = useQuery({
    queryKey: ["normas", "todas", inativas],
    queryFn: () => getNormas(undefined, inativas),
  });
  const atualizar = () => qc.invalidateQueries({ queryKey: ["normas"] });

  const desativar = useMutation({
    mutationFn: (n: Norma) => desativarNorma(n.id!),
    onSuccess: atualizar,
    onError: (e) => setErro(erroDe(e, "Não foi possível desativar a norma.")),
  });
  const reativar = useMutation({
    mutationFn: (n: Norma) => reativarNorma(n.id!),
    onSuccess: atualizar,
    onError: (e) => setErro(erroDe(e, "Não foi possível reativar a norma.")),
  });

  const lista = useMemo(() => {
    const l = (normas ?? []).filter((n) => !tipo || n.tipo === tipo);
    // Do usuário primeiro (são as que o laboratório mexe), depois as de fábrica
    return [...l.filter((n) => n.origem === "usuario"), ...l.filter((n) => n.origem === "fabrica")];
  }, [normas, tipo]);

  return (
    <div className="h-full overflow-y-auto">
      <div className="max-w-6xl mx-auto p-6 space-y-5">
        <div className="flex items-start justify-between gap-4">
          <div>
            <h1 className="text-xl font-semibold text-white flex items-center gap-2">
              <BookOpen size={20} className="text-accent" /> Normas
            </h1>
            <p className="text-sm text-muted mt-1 max-w-3xl">
              Escolher uma norma no Controle já preenche velocidade e corpo de prova, e no relatório já preenche
              os resultados e os requisitos de aprovação. As normas de fábrica vêm prontas e travadas; o laboratório
              pode criar as suas, do zero ou duplicando uma de fábrica.
            </p>
          </div>
          {pode && (
            <button onClick={() => setAberta({ norma: null, modo: "nova" })}
              className="flex items-center gap-1.5 px-3 py-2 bg-accent text-bg rounded-lg font-semibold text-sm hover:bg-accent/90 transition-colors flex-shrink-0">
              <Plus size={15} /> Nova norma
            </button>
          )}
        </div>

        <div className="flex gap-3 items-start rounded-xl border border-amber-500/30 bg-amber-500/5 px-4 py-3">
          <ShieldAlert size={18} className="text-amber-300 flex-shrink-0 mt-0.5" />
          <p className="text-xs text-slate-300 leading-relaxed">
            <b className="text-amber-200">Responsabilidade.</b> O sistema garante os cálculos (tensão, alongamento,
            força, módulo), que são fixos e estão descritos no Manual de Cálculos. Numa norma configurada pelo usuário,
            a escolha dos parâmetros (velocidade, dimensões do corpo de prova, nº de CPs) e dos requisitos de aprovação
            conforme a norma é responsabilidade do laboratório, que deve validar o método (ISO/IEC 17025). Toda norma
            do usuário sai identificada no relatório, com revisão e autor, e cada alteração fica no registro de atividades.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <div className="flex gap-1 bg-surface border border-border rounded-lg p-0.5">
            {([["", "Todas"], ["tracao", "Tração"], ["flexao", "Flexão"]] as const).map(([k, l]) => (
              <button key={k} onClick={() => setTipo(k)}
                className={clsx("px-3 py-1.5 rounded-md text-xs transition-colors",
                  tipo === k ? "bg-accent text-bg font-semibold" : "text-muted hover:text-white")}>{l}</button>
            ))}
          </div>
          <label className="flex items-center gap-2 text-xs text-muted">
            <input type="checkbox" checked={inativas} onChange={(e) => setInativas(e.target.checked)} />
            Mostrar desativadas
          </label>
          {!pode && (
            <span className="text-xs text-muted">
              Seu acesso só consulta as normas. Para criar ou editar, peça ao acesso mestre para liberar "Pode configurar normas".
            </span>
          )}
        </div>
        {erro && <p className="text-xs text-red-400">{erro}</p>}

        <div className="bg-surface border border-border rounded-xl overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-xs text-muted border-b border-border">
                <th className="px-4 py-2.5 font-medium">Norma</th>
                <th className="px-4 py-2.5 font-medium">Tipo</th>
                <th className="px-4 py-2.5 font-medium">Velocidade</th>
                <th className="px-4 py-2.5 font-medium">Requisitos</th>
                <th className="px-4 py-2.5 font-medium">Origem</th>
                <th className="px-4 py-2.5" />
              </tr>
            </thead>
            <tbody>
              {isLoading && <tr><td colSpan={6} className="px-4 py-6 text-center text-muted text-xs">Carregando...</td></tr>}
              {lista.map((n) => (
                <tr key={n.id ?? `f-${n.codigo}`} className={clsx("border-b border-border/50 last:border-0", !n.ativa && "opacity-50")}>
                  <td className="px-4 py-2.5">
                    <div className="text-white font-medium">{n.codigo}</div>
                    <div className="text-[11px] text-muted">{[n.material, n.corpo_prova].filter(Boolean).join(" · ")}</div>
                  </td>
                  <td className="px-4 py-2.5 text-xs text-slate-300">{n.tipo === "flexao" ? "Flexão" : "Tração"}</td>
                  <td className="px-4 py-2.5 text-xs text-slate-300 whitespace-nowrap">
                    {n.velocidade_mm_min != null ? `${num(n.velocidade_mm_min)} mm/min` : "—"}
                  </td>
                  <td className="px-4 py-2.5 text-xs text-slate-300">{resumoRequisitos(n)}</td>
                  <td className="px-4 py-2.5 text-xs whitespace-nowrap">
                    {n.origem === "fabrica" ? (
                      <span className="flex items-center gap-1 text-muted"><Lock size={12} /> Fábrica</span>
                    ) : (
                      <span className="text-accent">
                        Usuário · rev. {n.revisao}
                        <span className="block text-[11px] text-muted">
                          {n.alterado_por_nome || n.criado_por_nome} · {data(n.alterado_em || n.criado_em)}
                          {!n.ativa && " · desativada"}
                        </span>
                      </span>
                    )}
                  </td>
                  <td className="px-4 py-2.5">
                    <div className="flex justify-end gap-1">
                      <Acao title="Ver detalhes" onClick={() => setAberta({ norma: n, modo: "ver" })}><Eye size={14} /></Acao>
                      {pode && n.ativa && (
                        <Acao title="Duplicar como norma do usuário" onClick={() => setAberta({ norma: n, modo: "duplicar" })}>
                          <Copy size={14} />
                        </Acao>
                      )}
                      {pode && n.origem === "usuario" && n.ativa && (
                        <>
                          <Acao title="Editar (gera nova revisão)" onClick={() => setAberta({ norma: n, modo: "editar" })}>
                            <Pencil size={14} />
                          </Acao>
                          <Acao title="Desativar" perigo onClick={() => {
                            if (window.confirm(`Desativar a norma "${n.codigo}"? Ela sai das listas, mas os ensaios e relatórios que a usaram continuam identificando a norma e a revisão.`)) desativar.mutate(n);
                          }}><Trash2 size={14} /></Acao>
                        </>
                      )}
                      {pode && n.origem === "usuario" && !n.ativa && (
                        <Acao title="Reativar" onClick={() => reativar.mutate(n)}><RotateCcw size={14} /></Acao>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {aberta && (
        <FormNorma
          inicial={aberta.norma}
          modo={aberta.modo}
          onFechar={() => setAberta(null)}
          onSalvo={() => { setAberta(null); atualizar(); }}
        />
      )}
    </div>
  );
}

function Acao({ title, onClick, children, perigo }: { title: string; onClick: () => void; children: React.ReactNode; perigo?: boolean }) {
  return (
    <button title={title} onClick={onClick}
      className={clsx("p-1.5 rounded text-muted transition-colors", perigo ? "hover:text-red-400" : "hover:text-accent")}>
      {children}
    </button>
  );
}

type FormState = Omit<NormaIn, "velocidade_mm_min" | "comprimento_inicial_mm" | "distancia_garras_mm" |
  "span_mm" | "largura_mm" | "espessura_mm" | "num_cps"> & {
  velocidade_mm_min: string; comprimento_inicial_mm: string; distancia_garras_mm: string;
  span_mm: string; largura_mm: string; espessura_mm: string; num_cps: string;
};

const CAMPOS_NUM = ["velocidade_mm_min", "comprimento_inicial_mm", "distancia_garras_mm",
  "span_mm", "largura_mm", "espessura_mm", "num_cps"] as const;

function paraForm(n: Norma | null, modo: string): FormState {
  const base: FormState = {
    codigo: "", titulo: "", tipo: "tracao", material: "", corpo_prova: "", observacao: "", base: "",
    modelo_relatorio: "padrao", resultados: ["tensao_max", "alongamento"], requisitos: [],
    velocidade_mm_min: "", comprimento_inicial_mm: "", distancia_garras_mm: "",
    span_mm: "", largura_mm: "", espessura_mm: "", num_cps: "",
  };
  if (!n) return base;
  const f: FormState = {
    ...base,
    codigo: modo === "duplicar" ? `${n.codigo} (lab)` : n.codigo,
    titulo: n.titulo, tipo: n.tipo, material: n.material, corpo_prova: n.corpo_prova,
    observacao: n.observacao, base: modo === "duplicar" ? n.codigo : n.base ?? "",
    modelo_relatorio: n.modelo_relatorio, resultados: [...n.resultados],
    requisitos: n.requisitos.map((r) => ({ ...r })),
  };
  for (const k of CAMPOS_NUM) f[k] = num(n[k] as number | null | undefined);
  return f;
}

function FormNorma({ inicial, modo, onFechar, onSalvo }: {
  inicial: Norma | null;
  modo: "ver" | "editar" | "nova" | "duplicar";
  onFechar: () => void;
  onSalvo: () => void;
}) {
  const [f, setF] = useState<FormState>(() => paraForm(inicial, modo));
  const [erro, setErro] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);
  const somenteLeitura = modo === "ver";
  const flexao = f.tipo === "flexao";
  const set = <K extends keyof FormState>(k: K, v: FormState[K]) => setF((x) => ({ ...x, [k]: v }));
  const setReq = (i: number, k: keyof RequisitoNorma, v: string) =>
    setF((x) => ({ ...x, requisitos: x.requisitos.map((r, j) => (j === i ? { ...r, [k]: v } : r)) }));

  const titulo = modo === "ver" ? inicial?.codigo ?? "Norma"
    : modo === "editar" ? `Editar ${inicial?.codigo} (vira rev. ${(inicial?.revisao ?? 1) + 1})`
    : modo === "duplicar" ? `Nova norma a partir de ${inicial?.codigo}` : "Nova norma";

  async function salvar(e: React.FormEvent) {
    e.preventDefault();
    setErro(null);
    const corpo: any = { ...f };
    for (const k of CAMPOS_NUM) {
      const v = lerNum(f[k]);
      if (Number.isNaN(v)) { setErro("Confira os campos numéricos: use só números (vírgula ou ponto)."); return; }
      corpo[k] = k === "num_cps" && v != null ? Math.round(v) : v;
    }
    setEnviando(true);
    try {
      if (modo === "editar" && inicial?.id != null) await editarNorma(inicial.id, corpo as NormaIn);
      else await criarNorma(corpo as NormaIn);
      onSalvo();
    } catch (err) {
      setErro(erroDe(err, "Não foi possível salvar a norma."));
    } finally {
      setEnviando(false);
    }
  }

  const campoNum = (k: (typeof CAMPOS_NUM)[number], label: string, placeholder = "") => (
    <Campo label={label}>
      <input value={f[k]} disabled={somenteLeitura} inputMode="decimal" placeholder={placeholder}
        onChange={(e) => set(k, e.target.value)} className={inputCls} />
    </Campo>
  );

  return (
    <div className="fixed inset-0 z-50 bg-black/60 flex items-center justify-center p-4" onClick={onFechar}>
      <div className="w-full max-w-2xl max-h-[92vh] overflow-y-auto bg-surface border border-border rounded-xl"
        onClick={(e) => e.stopPropagation()}>
        <div className="flex items-center justify-between px-5 py-3.5 border-b border-border sticky top-0 bg-surface z-10">
          <h2 className="font-semibold text-white flex items-center gap-2">
            {inicial?.origem === "fabrica" && modo === "ver" && <Lock size={14} className="text-muted" />}
            {titulo}
          </h2>
          <button onClick={onFechar} className="text-muted hover:text-white"><X size={16} /></button>
        </div>
        <form onSubmit={salvar} className="p-5 space-y-4">
          {modo === "ver" && inicial && (
            <p className="text-xs text-muted">
              {inicial.origem === "fabrica"
                ? "Norma de fábrica: validada pela AUTOMATIC e travada. Para mudar algo, duplique como norma do usuário."
                : `Norma do usuário, rev. ${inicial.revisao}. Criada por ${inicial.criado_por_nome || inicial.criado_por} em ${data(inicial.criado_em)}`
                  + (inicial.revisao && inicial.revisao > 1 ? `; última alteração por ${inicial.alterado_por_nome || inicial.alterado_por} em ${data(inicial.alterado_em)}.` : ".")
                  + (inicial.base ? ` Copiada de ${inicial.base}.` : "")}
            </p>
          )}
          <div className="grid grid-cols-3 gap-3">
            <div className="col-span-2">
              <Campo label="Código *">
                <input autoFocus={!somenteLeitura} value={f.codigo} disabled={somenteLeitura} className={inputCls}
                  placeholder="ex.: ISO 527-2 – PP Cliente X" onChange={(e) => set("codigo", e.target.value)} />
              </Campo>
            </div>
            <Campo label="Tipo de ensaio">
              <select value={f.tipo} disabled={somenteLeitura || modo === "editar"} className={inputCls}
                onChange={(e) => set("tipo", e.target.value as FormState["tipo"])}>
                <option value="tracao">Tração</option>
                <option value="flexao">Flexão</option>
              </select>
            </Campo>
          </div>
          <Campo label="Título">
            <input value={f.titulo} disabled={somenteLeitura} className={inputCls}
              placeholder="ex.: Plásticos — Propriedades de tração" onChange={(e) => set("titulo", e.target.value)} />
          </Campo>
          <div className="grid grid-cols-2 gap-3">
            <Campo label="Material">
              <input value={f.material} disabled={somenteLeitura} className={inputCls} placeholder="ex.: Plásticos"
                onChange={(e) => set("material", e.target.value)} />
            </Campo>
            <Campo label="Corpo de prova">
              <input value={f.corpo_prova} disabled={somenteLeitura} className={inputCls} placeholder="ex.: Tipo 1A (170 × 10 × 4 mm)"
                onChange={(e) => set("corpo_prova", e.target.value)} />
            </Campo>
          </div>

          <p className="text-xs font-medium text-muted uppercase tracking-wide pt-1">Parâmetros do ensaio</p>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            {campoNum("velocidade_mm_min", "Velocidade (mm/min)")}
            {flexao ? (
              <>
                {campoNum("span_mm", "Vão (mm)")}
                {campoNum("largura_mm", "Largura (mm)")}
                {campoNum("espessura_mm", "Espessura (mm)")}
              </>
            ) : (
              <>
                {campoNum("comprimento_inicial_mm", "L₀ (mm)")}
                {campoNum("distancia_garras_mm", "Distância entre garras (mm)")}
              </>
            )}
            {campoNum("num_cps", "Nº de CPs", "ex.: 5")}
          </div>

          {!flexao && (
            <>
              <p className="text-xs font-medium text-muted uppercase tracking-wide pt-1">Relatório</p>
              <Campo label="Modelo do relatório resumido">
                <select value={f.modelo_relatorio} disabled={somenteLeitura} className={inputCls}
                  onChange={(e) => set("modelo_relatorio", e.target.value as ModeloRelatorioNorma)}>
                  {MODELOS.map(([k, l]) => <option key={k} value={k}>{l}</option>)}
                </select>
              </Campo>
              {f.modelo_relatorio === "padrao" ? (
                <>
                  <div>
                    <span className="text-xs font-medium text-muted block mb-1.5">Resultados que aparecem</span>
                    <div className="flex flex-wrap gap-4">
                      {RESULTADOS.map(([k, l, u]) => (
                        <label key={k} className="flex items-center gap-2 text-sm text-slate-300">
                          <input type="checkbox" disabled={somenteLeitura} checked={f.resultados.includes(k)}
                            onChange={(e) => set("resultados", e.target.checked
                              ? RESULTADOS.map(([x]) => x).filter((x) => x === k || f.resultados.includes(x))
                              : f.resultados.filter((x) => x !== k))} />
                          {l} ({u})
                        </label>
                      ))}
                    </div>
                  </div>
                  <div className="space-y-2">
                    <span className="text-xs font-medium text-muted block">
                      Requisitos de aprovação (cada um sai Aprovado/Reprovado comparando o pior CP do lote)
                    </span>
                    {f.requisitos.map((r, i) => (
                      <div key={i} className="grid grid-cols-[1.4fr_0.6fr_0.8fr_1.2fr_auto] gap-2 items-center">
                        <select value={r.propriedade} disabled={somenteLeitura} className={inputCls}
                          onChange={(e) => setReq(i, "propriedade", e.target.value)}>
                          {RESULTADOS.map(([k, l]) => <option key={k} value={k}>{l}</option>)}
                        </select>
                        <select value={r.criterio} disabled={somenteLeitura} className={inputCls}
                          onChange={(e) => setReq(i, "criterio", e.target.value)}>
                          <option value=">=">≥ mín.</option>
                          <option value="<=">≤ máx.</option>
                        </select>
                        <div className="flex items-center gap-1">
                          <input value={r.valor} disabled={somenteLeitura} inputMode="decimal" className={inputCls}
                            onChange={(e) => setReq(i, "valor", e.target.value)} />
                          <span className="text-xs text-muted w-8">{ROTULO_RES[r.propriedade]?.u}</span>
                        </div>
                        <input value={r.referencia} disabled={somenteLeitura} className={inputCls}
                          placeholder="cláusula (opcional)" onChange={(e) => setReq(i, "referencia", e.target.value)} />
                        {!somenteLeitura ? (
                          <button type="button" title="Remover requisito"
                            onClick={() => set("requisitos", f.requisitos.filter((_, j) => j !== i))}
                            className="p-1.5 text-muted hover:text-red-400"><Trash2 size={14} /></button>
                        ) : <span />}
                      </div>
                    ))}
                    {!f.requisitos.length && <p className="text-xs text-muted">Sem requisitos: o relatório não sai com aprovado/reprovado automático.</p>}
                    {!somenteLeitura && (
                      <button type="button"
                        onClick={() => set("requisitos", [...f.requisitos, { propriedade: "tensao_max", criterio: ">=", valor: "", referencia: "" }])}
                        className="flex items-center gap-1 text-xs text-accent hover:underline">
                        <Plus size={13} /> Adicionar requisito
                      </button>
                    )}
                  </div>
                </>
              ) : (
                <p className="text-xs text-muted">
                  O relatório mostra a força máxima de cada CP e o operador classifica a falha (dúctil ou frágil).
                  Aprovado só quando todos os CPs forem dúcteis.
                </p>
              )}
            </>
          )}
          {flexao && (
            <p className="text-xs text-muted">
              Na flexão a norma preenche o setup do ensaio (velocidade e geometria); o relatório de flexão não tem requisitos.
            </p>
          )}

          <Campo label="Observação">
            <textarea value={f.observacao} disabled={somenteLeitura} rows={2} className={inputCls}
              placeholder="ex.: cláusula da norma, edição, particularidades do método"
              onChange={(e) => set("observacao", e.target.value)} />
          </Campo>

          {!somenteLeitura && (
            <p className="text-[11px] text-amber-200/80">
              Os cálculos são sempre os do sistema. Os parâmetros e requisitos que você define aqui são
              responsabilidade do laboratório e saem no relatório como "norma configurada pelo usuário".
            </p>
          )}
          {erro && <p className="text-xs text-red-400">{erro}</p>}
          <div className="flex gap-2 pt-1">
            {!somenteLeitura && (
              <button type="submit" disabled={!f.codigo.trim() || enviando}
                className="flex-1 px-4 py-2 bg-accent text-bg rounded-lg font-semibold text-sm hover:bg-accent/90 transition-colors disabled:opacity-50">
                {enviando ? "Salvando..." : modo === "editar" ? "Salvar nova revisão" : "Criar norma"}
              </button>
            )}
            <button type="button" onClick={onFechar}
              className="px-4 py-2 rounded-lg border border-border text-sm text-muted hover:text-white transition-colors">
              {somenteLeitura ? "Fechar" : "Cancelar"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

function Campo({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <label className="block">
      <span className="text-xs font-medium text-muted block mb-1.5">{label}</span>
      {children}
    </label>
  );
}
