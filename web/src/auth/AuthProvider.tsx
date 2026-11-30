import { useCallback, useEffect, useMemo, useState } from 'react'
import type { ReactNode } from 'react'
import { api, getToken, setToken, setUnauthorizedHandler } from '../api/client'
import type { AuthResponse } from '../api/types'
import { AuthContext } from './auth'
import type { AuthState } from './auth'

const EMAIL_KEY = 'claim_email'

function readEmail(): string | null {
  try {
    return localStorage.getItem(EMAIL_KEY)
  } catch {
    return null
  }
}

function writeEmail(email: string | null): void {
  try {
    if (email) {
      localStorage.setItem(EMAIL_KEY, email)
    } else {
      localStorage.removeItem(EMAIL_KEY)
    }
  } catch {
    // ignore: storage is only a convenience
  }
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setTokenState] = useState<string | null>(() => getToken())
  const [email, setEmail] = useState<string | null>(() => readEmail())

  const logout = useCallback(() => {
    setToken(null)
    writeEmail(null)
    setTokenState(null)
    setEmail(null)
  }, [])

  const accept = useCallback((response: AuthResponse) => {
    setToken(response.token)
    writeEmail(response.email)
    setTokenState(response.token)
    setEmail(response.email)
  }, [])

  useEffect(() => {
    setUnauthorizedHandler(logout)
    return () => setUnauthorizedHandler(null)
  }, [logout])

  const login = useCallback(
    async (emailInput: string, password: string) => {
      accept(await api.post<AuthResponse>('/auth/login', { email: emailInput, password }))
    },
    [accept],
  )

  const register = useCallback(
    async (emailInput: string, password: string) => {
      accept(await api.post<AuthResponse>('/auth/register', { email: emailInput, password }))
    },
    [accept],
  )

  const value = useMemo<AuthState>(
    () => ({ email, isAuthenticated: token !== null, login, register, logout }),
    [email, token, login, register, logout],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}