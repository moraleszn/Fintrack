import { EVENTO_NAO_AUTORIZADO, lerToken, limparToken } from "./auth"
import type {
  CategoriaResumo,
  Filtros,
  Lancamento,
  LancamentoInput,
  Orcamento,
  OrcamentoAtualizacao,
  OrcamentoDesempenho,
  OrcamentoInput,
  ProcessamentoResultado,
  Recorrencia,
  RecorrenciaAtualizacao,
  RecorrenciaInput,
  Resumo,
  TipoLancamento,
  Token,
  Usuario,
} from "./types"

export const API_URL = (
  import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000"
).replace(/\/$/, "")

export class ApiError extends Error {
  status: number

  constructor(status: number, message: string) {
    super(message)
    this.name = "ApiError"
    this.status = status
  }
}

export function registrarUsuario(dados: {
  nome: string
  email: string
  senha: string
}): Promise<Usuario> {
  return requisitar<Usuario>("/auth/registro", {
    method: "POST",
    body: JSON.stringify(dados),
  })
}

export function entrar(email: string, senha: string): Promise<Token> {
  const corpo = new URLSearchParams({ username: email, password: senha })
  return requisitar<Token>("/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: corpo.toString(),
  })
}

export function obterUsuarioAtual(): Promise<Usuario> {
  return requisitar<Usuario>("/auth/eu")
}

function paraQueryString(filtros: Filtros): string {
  const params = new URLSearchParams()
  if (filtros.data_inicio) params.set("data_inicio", filtros.data_inicio)
  if (filtros.data_fim) params.set("data_fim", filtros.data_fim)
  if (filtros.categoria) params.set("categoria", filtros.categoria)
  const query = params.toString()
  return query ? `?${query}` : ""
}

async function requisitar<T>(caminho: string, init?: RequestInit): Promise<T> {
  const headers = new Headers(init?.headers)
  if (!headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json")
  }

  const token = lerToken()
  if (token && !headers.has("Authorization")) {
    headers.set("Authorization", `Bearer ${token}`)
  }

  let resposta: Response
  try {
    resposta = await fetch(`${API_URL}${caminho}`, { ...init, headers })
  } catch {
    throw new ApiError(
      0,
      `Nao foi possivel conectar em ${API_URL}. A API esta rodando?`,
    )
  }

  if (resposta.status === 204) {
    return undefined as T
  }

  if (resposta.status === 401 && caminho !== "/auth/login") {
    limparToken()
    window.dispatchEvent(new Event(EVENTO_NAO_AUTORIZADO))
  }

  const corpo = await resposta.json().catch(() => null)

  if (!resposta.ok) {
    const detalhe =
      corpo && typeof corpo === "object" && "detail" in corpo
        ? (corpo as { detail: unknown }).detail
        : resposta.statusText
    const mensagem =
      typeof detalhe === "string" ? detalhe : JSON.stringify(detalhe)
    throw new ApiError(resposta.status, mensagem)
  }

  return corpo as T
}

export function listarLancamentos(
  tipo: TipoLancamento,
  filtros: Filtros,
): Promise<Lancamento[]> {
  return requisitar<Lancamento[]>(`/${tipo}${paraQueryString(filtros)}`)
}

export function criarLancamento(
  tipo: TipoLancamento,
  dados: LancamentoInput,
): Promise<Lancamento> {
  return requisitar<Lancamento>(`/${tipo}`, {
    method: "POST",
    body: JSON.stringify(dados),
  })
}

export function atualizarLancamento(
  tipo: TipoLancamento,
  id: number,
  dados: LancamentoInput,
): Promise<Lancamento> {
  return requisitar<Lancamento>(`/${tipo}/${id}`, {
    method: "PATCH",
    body: JSON.stringify(dados),
  })
}

export function excluirLancamento(
  tipo: TipoLancamento,
  id: number,
): Promise<void> {
  return requisitar<void>(`/${tipo}/${id}`, { method: "DELETE" })
}

export function obterResumo(filtros: Filtros): Promise<Resumo> {
  return requisitar<Resumo>(`/resumo${paraQueryString(filtros)}`)
}

export function obterResumoPorCategoria(
  filtros: Filtros,
): Promise<CategoriaResumo[]> {
  return requisitar<CategoriaResumo[]>(
    `/resumo/categorias${paraQueryString({ data_inicio: filtros.data_inicio, data_fim: filtros.data_fim })}`,
  )
}

export function listarOrcamentos(
  ano: number,
  mes: number,
): Promise<Orcamento[]> {
  return requisitar<Orcamento[]>(`/orcamentos?ano=${ano}&mes=${mes}`)
}

export function criarOrcamento(dados: OrcamentoInput): Promise<Orcamento> {
  return requisitar<Orcamento>("/orcamentos", {
    method: "POST",
    body: JSON.stringify(dados),
  })
}

export function atualizarOrcamento(
  id: number,
  dados: OrcamentoAtualizacao,
): Promise<Orcamento> {
  return requisitar<Orcamento>(`/orcamentos/${id}`, {
    method: "PATCH",
    body: JSON.stringify(dados),
  })
}

export function excluirOrcamento(id: number): Promise<void> {
  return requisitar<void>(`/orcamentos/${id}`, { method: "DELETE" })
}

export function obterDesempenhoOrcamentos(
  ano: number,
  mes: number,
): Promise<OrcamentoDesempenho[]> {
  return requisitar<OrcamentoDesempenho[]>(
    `/orcamentos/desempenho?ano=${ano}&mes=${mes}`,
  )
}

export function listarRecorrencias(): Promise<Recorrencia[]> {
  return requisitar<Recorrencia[]>("/recorrencias")
}

export function criarRecorrencia(
  dados: RecorrenciaInput,
): Promise<Recorrencia> {
  return requisitar<Recorrencia>("/recorrencias", {
    method: "POST",
    body: JSON.stringify(dados),
  })
}

export function atualizarRecorrencia(
  id: number,
  dados: RecorrenciaAtualizacao,
): Promise<Recorrencia> {
  return requisitar<Recorrencia>(`/recorrencias/${id}`, {
    method: "PATCH",
    body: JSON.stringify(dados),
  })
}

export function excluirRecorrencia(id: number): Promise<void> {
  return requisitar<void>(`/recorrencias/${id}`, { method: "DELETE" })
}

export function processarRecorrencias(): Promise<ProcessamentoResultado> {
  return requisitar<ProcessamentoResultado>("/recorrencias/processar", {
    method: "POST",
  })
}
