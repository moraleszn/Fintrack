import { useEffect, useState } from "react"
import { API_URL, obterUsuarioAtual } from "./api"
import { EVENTO_NAO_AUTORIZADO, lerToken, limparToken } from "./auth"
import { Categorias } from "./components/Categorias"
import { Filtros } from "./components/Filtros"
import { Lancamentos } from "./components/Lancamentos"
import { Login } from "./components/Login"
import { Orcamentos } from "./components/Orcamentos"
import { Recorrencias } from "./components/Recorrencias"
import { Resumo } from "./components/Resumo"
import {
  IconeAtualizar,
  IconeCategoria,
  IconeDespesa,
  IconeOrcamento,
  IconeReceita,
  IconeRecorrencia,
  IconeResumo,
} from "./components/Icones"
import type { Filtros as FiltrosApi, Usuario } from "./types"

type Aba =
  | "resumo"
  | "orcamentos"
  | "recorrencias"
  | "receitas"
  | "despesas"
  | "categorias"

type EstadoSessao = "carregando" | "anonimo" | "autenticado"

const ABAS: {
  id: Aba
  rotulo: string
  titulo: string
  Icone: typeof IconeResumo
}[] = [
  { id: "resumo", rotulo: "Resumo", titulo: "Visao geral", Icone: IconeResumo },
  {
    id: "orcamentos",
    rotulo: "Orcamentos",
    titulo: "Orcamentos",
    Icone: IconeOrcamento,
  },
  {
    id: "recorrencias",
    rotulo: "Recorrencias",
    titulo: "Recorrencias",
    Icone: IconeRecorrencia,
  },
  { id: "receitas", rotulo: "Receitas", titulo: "Receitas", Icone: IconeReceita },
  { id: "despesas", rotulo: "Despesas", titulo: "Despesas", Icone: IconeDespesa },
  {
    id: "categorias",
    rotulo: "Por categoria",
    titulo: "Por categoria",
    Icone: IconeCategoria,
  },
]

export default function App() {
  const [estado, setEstado] = useState<EstadoSessao>(() =>
    lerToken() ? "carregando" : "anonimo",
  )
  const [usuario, setUsuario] = useState<Usuario | null>(null)

  useEffect(() => {
    if (estado !== "carregando") return
    let ativo = true

    obterUsuarioAtual()
      .then((dados) => {
        if (ativo) {
          setUsuario(dados)
          setEstado("autenticado")
        }
      })
      .catch(() => {
        if (ativo) {
          limparToken()
          setUsuario(null)
          setEstado("anonimo")
        }
      })

    return () => {
      ativo = false
    }
  }, [estado])

  useEffect(() => {
    function aoPerderSessao() {
      setUsuario(null)
      setEstado("anonimo")
    }
    window.addEventListener(EVENTO_NAO_AUTORIZADO, aoPerderSessao)
    return () =>
      window.removeEventListener(EVENTO_NAO_AUTORIZADO, aoPerderSessao)
  }, [])

  if (estado === "carregando") {
    return <p className="estado carregando-sessao">Carregando sessao...</p>
  }

  if (estado === "anonimo" || !usuario) {
    return <Login onAutenticado={() => setEstado("carregando")} />
  }

  return (
    <Dashboard
      usuario={usuario}
      onSair={() => {
        limparToken()
        setUsuario(null)
        setEstado("anonimo")
      }}
    />
  )
}

function Dashboard({
  usuario,
  onSair,
}: {
  usuario: Usuario
  onSair: () => void
}) {
  const [aba, setAba] = useState<Aba>("resumo")
  const [filtros, setFiltros] = useState<FiltrosApi>({})
  const [versao, setVersao] = useState(0)

  function atualizar() {
    setVersao((valor) => valor + 1)
  }

  const abaAtual = ABAS.find((item) => item.id === aba) ?? ABAS[0]

  const descricaoFiltros = [
    filtros.data_inicio && filtros.data_fim
      ? `Periodo: ${filtros.data_inicio} a ${filtros.data_fim}`
      : "",
    filtros.categoria ? `Categoria: ${filtros.categoria}` : "",
  ]
    .filter(Boolean)
    .join("  |  ")

  const descricaoTopo =
    aba === "orcamentos"
      ? "Planejado x realizado no mes selecionado."
      : aba === "recorrencias"
        ? "Lancamentos fixos gerados sob demanda, sem duplicar."
        : descricaoFiltros || "Sem filtros aplicados: todos os lancamentos."

  return (
    <div className="layout">
      <aside className="sidebar">
        <div className="marca">
          <span className="marca-simbolo">F</span>
          <div>
            <strong>Fintrack</strong>
            <small>Controle financeiro pessoal</small>
          </div>
        </div>

        <nav className="nav-lateral" aria-label="Secoes do dashboard">
          {ABAS.map((item) => {
            const Icone = item.Icone
            return (
              <button
                key={item.id}
                type="button"
                className={`nav-item${aba === item.id ? " ativa" : ""}`}
                onClick={() => setAba(item.id)}
                aria-current={aba === item.id ? "page" : undefined}
              >
                <Icone />
                <span>{item.rotulo}</span>
              </button>
            )
          })}
        </nav>

        <div className="filtros-cartao">
          <Filtros
            onAplicar={(novos) => setFiltros(novos)}
            onLimpar={() => setFiltros({})}
          />
        </div>

        <div className="usuario-sessao">
          <span>{usuario.nome}</span>
          <small>{usuario.email}</small>
          <button
            type="button"
            className="botao neutro pequeno"
            onClick={onSair}
          >
            Sair
          </button>
        </div>

        <p className="api-info">API: {API_URL}</p>
      </aside>

      <main className="conteudo">
        <header className="topo">
          <div className="topo-texto">
            <h1>{abaAtual.titulo}</h1>
            <p>{descricaoTopo}</p>
          </div>
          <button type="button" className="botao neutro" onClick={atualizar}>
            <IconeAtualizar />
            Atualizar
          </button>
        </header>

        <div className="aba-conteudo">
          {aba === "resumo" && <Resumo filtros={filtros} versao={versao} />}
          {aba === "orcamentos" && <Orcamentos versao={versao} />}
          {aba === "recorrencias" && (
            <Recorrencias versao={versao} onMutacao={atualizar} />
          )}
          {aba === "receitas" && (
            <Lancamentos
              tipo="receitas"
              filtros={filtros}
              versao={versao}
              onMutacao={atualizar}
            />
          )}
          {aba === "despesas" && (
            <Lancamentos
              tipo="despesas"
              filtros={filtros}
              versao={versao}
              onMutacao={atualizar}
            />
          )}
          {aba === "categorias" && (
            <Categorias filtros={filtros} versao={versao} />
          )}
        </div>
      </main>
    </div>
  )
}
