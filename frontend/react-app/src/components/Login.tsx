import { useState } from "react"
import type { FormEvent } from "react"
import { entrar, registrarUsuario } from "../api"
import { salvarToken } from "../auth"

interface Props {
  onAutenticado: () => void
}

type Modo = "entrar" | "registrar"

export function Login({ onAutenticado }: Props) {
  const [modo, setModo] = useState<Modo>("entrar")
  const [nome, setNome] = useState("")
  const [email, setEmail] = useState("")
  const [senha, setSenha] = useState("")
  const [erro, setErro] = useState("")
  const [enviando, setEnviando] = useState(false)

  function alternar(novo: Modo) {
    setModo(novo)
    setErro("")
  }

  async function enviar(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setErro("")

    if (modo === "registrar" && !nome.trim()) {
      setErro("Informe seu nome.")
      return
    }
    if (senha.length < 8) {
      setErro("A senha deve ter ao menos 8 caracteres.")
      return
    }

    setEnviando(true)
    try {
      if (modo === "registrar") {
        await registrarUsuario({
          nome: nome.trim(),
          email: email.trim(),
          senha,
        })
      }
      const token = await entrar(email.trim(), senha)
      salvarToken(token.access_token)
      onAutenticado()
    } catch (falha) {
      setErro(falha instanceof Error ? falha.message : "Nao foi possivel entrar.")
      setEnviando(false)
    }
  }

  return (
    <div className="tela-login">
      <div className="login-cartao">
        <div className="login-marca">
          <span className="marca-simbolo">F</span>
          <div>
            <strong>Fintrack</strong>
            <small>Controle financeiro pessoal</small>
          </div>
        </div>

        <div className="login-abas" role="tablist">
          <button
            type="button"
            role="tab"
            aria-selected={modo === "entrar"}
            className={`login-aba${modo === "entrar" ? " ativa" : ""}`}
            onClick={() => alternar("entrar")}
          >
            Entrar
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={modo === "registrar"}
            className={`login-aba${modo === "registrar" ? " ativa" : ""}`}
            onClick={() => alternar("registrar")}
          >
            Criar conta
          </button>
        </div>

        <form className="login-form" onSubmit={enviar}>
          {modo === "registrar" && (
            <label className="campo">
              Nome
              <input
                value={nome}
                onChange={(event) => setNome(event.target.value)}
                placeholder="Seu nome"
                autoComplete="name"
                required
              />
            </label>
          )}

          <label className="campo">
            Email
            <input
              type="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              placeholder="voce@exemplo.com"
              autoComplete="email"
              required
            />
          </label>

          <label className="campo">
            Senha
            <input
              type="password"
              value={senha}
              onChange={(event) => setSenha(event.target.value)}
              placeholder="Minimo de 8 caracteres"
              autoComplete={
                modo === "registrar" ? "new-password" : "current-password"
              }
              minLength={8}
              required
            />
          </label>

          {erro && <p className="alerta erro compacto">{erro}</p>}

          <button
            type="submit"
            className="botao primario login-enviar"
            disabled={enviando}
          >
            {enviando
              ? "Enviando..."
              : modo === "registrar"
                ? "Criar conta e entrar"
                : "Entrar"}
          </button>
        </form>
      </div>
    </div>
  )
}
