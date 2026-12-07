import type {
  ActionLog,
  Dashboard,
  Department,
  Employee,
  Provider,
  StatusOption,
  Task,
} from '../types'

const API = '/api'

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API}${path}`, {
    headers: { 'Content-Type': 'application/json', ...(init?.headers || {}) },
    ...init,
  })
  if (!response.ok) {
    let detail: unknown = await response.text()
    try {
      detail = JSON.parse(detail as string)
    } catch {
      /* plain text */
    }
    throw Object.assign(new Error('API-Fehler'), { status: response.status, detail })
  }
  if (response.status === 204) {
    return undefined as T
  }
  return response.json() as Promise<T>
}

export const api = {
  dashboard: () => request<Dashboard>('/dashboard'),
  departments: {
    list: () => request<Department[]>('/departments'),
    create: (body: Partial<Department>) =>
      request<Department>('/departments', { method: 'POST', body: JSON.stringify(body) }),
    update: (id: number, body: Partial<Department>) =>
      request<Department>(`/departments/${id}`, { method: 'PATCH', body: JSON.stringify(body) }),
    remove: (id: number) => request<void>(`/departments/${id}`, { method: 'DELETE' }),
  },
  employees: {
    list: () => request<Employee[]>('/employees'),
    create: (body: Record<string, unknown>) =>
      request<Employee>('/employees', { method: 'POST', body: JSON.stringify(body) }),
    update: (id: number, body: Record<string, unknown>) =>
      request<Employee>(`/employees/${id}`, { method: 'PATCH', body: JSON.stringify(body) }),
    remove: (id: number) => request<void>(`/employees/${id}`, { method: 'DELETE' }),
  },
  tasks: {
    list: () => request<Task[]>('/tasks'),
    statuses: () => request<StatusOption[]>('/tasks/statuses'),
    create: (body: Record<string, unknown>) =>
      request<Task>('/tasks', { method: 'POST', body: JSON.stringify(body) }),
    update: (id: number, body: Record<string, unknown>) =>
      request<Task>(`/tasks/${id}`, { method: 'PATCH', body: JSON.stringify(body) }),
    start: (id: number) => request<Task>(`/tasks/${id}/start`, { method: 'POST' }),
    remove: (id: number) => request<void>(`/tasks/${id}`, { method: 'DELETE' }),
  },
  providers: {
    list: () => request<Provider[]>('/providers'),
    types: () => request<{ type: string; label: string }[]>('/providers/types'),
    create: (body: Record<string, unknown>) =>
      request<Provider>('/providers', { method: 'POST', body: JSON.stringify(body) }),
    update: (id: number, body: Record<string, unknown>) =>
      request<Provider>(`/providers/${id}`, { method: 'PATCH', body: JSON.stringify(body) }),
    remove: (id: number) => request<void>(`/providers/${id}`, { method: 'DELETE' }),
    test: (id: number) =>
      request<{ ok: boolean; message: string; models: string[] }>(`/providers/${id}/test`, {
        method: 'POST',
      }),
  },
  system: {
    emergency: () => request<{ active: boolean }>('/system/emergency-stop'),
    setEmergency: (active: boolean) =>
      request<{ active: boolean }>('/system/emergency-stop', {
        method: 'POST',
        body: JSON.stringify({ active }),
      }),
    logs: () => request<ActionLog[]>('/system/action-logs'),
  },
}

export function formatApiError(error: unknown): string {
  const err = error as { detail?: unknown; message?: string }
  const detail = err.detail
  if (detail && typeof detail === 'object' && detail !== null) {
    const obj = detail as { code?: string; message?: string; detail?: { code?: string; message?: string } }
    if (obj.code && obj.message) return `${obj.message} (${obj.code})`
    if (obj.detail?.code && obj.detail?.message) return `${obj.detail.message} (${obj.detail.code})`
    if (typeof (detail as { detail?: string }).detail === 'string') {
      return (detail as { detail: string }).detail
    }
  }
  if (typeof detail === 'string') return detail
  return err.message || 'Unbekannter Fehler'
}