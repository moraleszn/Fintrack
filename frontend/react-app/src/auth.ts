const CHAVE_TOKEN = "fintrack.token"

export const EVENTO_NAO_AUTORIZADO = "fintrack:nao-autorizado"

export function lerToken(): string | null {
  try {
    return localStorage.getItem(CHAVE_TOKEN)
  } catch {
    return null
  }
}

export function salvarToken(token: string): void {
  try {
    localStorage.setItem(CHAVE_TOKEN, token)
  } catch {
    return
  }
}

export function limparToken(): void {
  try {
    localStorage.removeItem(CHAVE_TOKEN)
  } catch {
    return
  }
}
