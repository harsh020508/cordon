import { createContext, useContext, type ReactNode } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api, ApiError } from '../api/client'
import type { User } from '../types'

interface AuthContextValue {
  user: User | null
  loading: boolean
  login: (email: string, password: string) => Promise<User>
  register: (fullName: string, email: string, password: string, avatarKey?: string) => Promise<User>
  logout: () => Promise<void>
  updateProfile: (fullName: string, avatarKey?: string) => Promise<User>
  updateName: (fullName: string) => Promise<User>
  refreshUser: () => void
}

const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient()

  const meQuery = useQuery<User | null>({
    queryKey: ['auth', 'me'],
    queryFn: async () => {
      try {
        return await api<User>('/auth/me')
      } catch (error) {
        if (error instanceof ApiError && error.status === 401) return null
        throw error
      }
    },
    retry: false,
    staleTime: 60_000,
  })

  const invalidate = () => queryClient.invalidateQueries({ queryKey: ['auth', 'me'] })

  const loginMutation = useMutation({
    mutationFn: (vars: { email: string; password: string }) =>
      api<User>('/auth/login', { method: 'POST', body: JSON.stringify(vars) }),
    onSuccess: (user) => {
      queryClient.setQueryData(['auth', 'me'], user)
      void invalidate()
    },
  })

  const registerMutation = useMutation({
    mutationFn: (vars: { fullName: string; email: string; password: string; avatarKey?: string }) =>
      api<User>('/auth/register', {
        method: 'POST',
        body: JSON.stringify({
          full_name: vars.fullName,
          email: vars.email,
          password: vars.password,
          avatar_key: vars.avatarKey ?? 'grid',
        }),
      }),
  })

  const logoutMutation = useMutation({
    mutationFn: () => api<void>('/auth/logout', { method: 'POST' }),
    onSuccess: () => {
      queryClient.clear()
      queryClient.setQueryData(['auth', 'me'], null)
    },
  })

  const updateMutation = useMutation({
    mutationFn: (vars: { fullName: string; avatarKey?: string }) =>
      api<User>('/auth/me', {
        method: 'PATCH',
        body: JSON.stringify({ full_name: vars.fullName, avatar_key: vars.avatarKey }),
      }),
    onSuccess: (user) => queryClient.setQueryData(['auth', 'me'], user),
  })

  return (
    <AuthContext.Provider
      value={{
        user: meQuery.data ?? null,
        loading: meQuery.isLoading,
        login: (email, password) => loginMutation.mutateAsync({ email, password }),
        register: (fullName, email, password, avatarKey) =>
          registerMutation.mutateAsync({ fullName, email, password, avatarKey }),
        logout: () => logoutMutation.mutateAsync(),
        updateProfile: (fullName, avatarKey) => updateMutation.mutateAsync({ fullName, avatarKey }),
        updateName: (fullName) => updateMutation.mutateAsync({ fullName }),
        refreshUser: () => void invalidate(),
      }}
    >
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider')
  return ctx
}
