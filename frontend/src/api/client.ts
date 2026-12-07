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
  tools: {
    list: (employeeId?: number) =>
      request<{ name: string; description: string; permission: string; dangerous: boolean }[]>(
        `/tools${employeeId ? `?employee_id=${employeeId}` : ''}`,
      ),
    invoke: (body: Record<string, unknown>) =>
      request<{
        ok: boolean
        data: Record<string, unknown>
        error?: string | null
        requires_approval?: boolean
        approval_id?: number | null
      }>('/tools/invoke', { method: 'POST', body: JSON.stringify(body) }),
    approvals: () =>
      request<
        {
          id: number
          employee_id: number
          task_id?: number | null
          tool_name: string
          arguments: Record<string, unknown>
          reason: string
          status: string
          created_at?: string | null
        }[]
      >('/tools/approvals'),
    decide: (id: number, approve: boolean, note = '') =>
      request<Record<string, unknown>>(`/tools/approvals/${id}/decide`, {
        method: 'POST',
        body: JSON.stringify({ approve, note }),
      }),
    invocations: () => request<Record<string, unknown>[]>('/tools/invocations'),
  },
  messenger: {
    channels: () =>
      request<{ id: number; name: string; channel_type: string }[]>('/messenger/channels'),
    createChannel: (body: Record<string, unknown>) =>
      request<{ id: number; name: string; channel_type: string }>('/messenger/channels', {
        method: 'POST',
        body: JSON.stringify(body),
      }),
    dm: (other_key: string) =>
      request<{ id: number; name: string; channel_type: string }>('/messenger/dm', {
        method: 'POST',
        body: JSON.stringify({ other_key }),
      }),
    history: (channelId: number) =>
      request<
        {
          id: number
          sender_key: string
          body: string
          created_at?: string | null
          attachments: { id: number; filename: string; size_bytes: number }[]
        }[]
      >(`/messenger/channels/${channelId}/messages`),
    post: (channelId: number, body: string) =>
      request<{ id: number }>(`/messenger/channels/${channelId}/messages`, {
        method: 'POST',
        body: JSON.stringify({ body }),
      }),
    search: (q: string) =>
      request<{ id: number; channel_id: number; body: string; sender_key: string }[]>(
        `/messenger/search?q=${encodeURIComponent(q)}`,
      ),
  },
  files: {
    list: (employeeId: number, path = '.') =>
      request<{ path: string; entries: { name: string; type: string; size?: number | null }[] }>(
        `/files/workspaces/${employeeId}?path=${encodeURIComponent(path)}`,
      ),
    read: (employeeId: number, path: string) =>
      request<{ path: string; content?: string }>(
        `/files/workspaces/${employeeId}/read?path=${encodeURIComponent(path)}`,
      ),
  },
  mcp: {
    list: () =>
      request<{ id: number; name: string; transport: string; endpoint: string; is_enabled: boolean }[]>(
        '/mcp',
      ),
    create: (body: Record<string, unknown>) =>
      request<{ id: number; name: string }>('/mcp', { method: 'POST', body: JSON.stringify(body) }),
    remove: (id: number) => request<void>(`/mcp/${id}`, { method: 'DELETE' }),
  },
  office: {
    layout: () => request<Record<string, unknown>>('/office/layout'),
    createRoom: (body: Record<string, unknown>) =>
      request<Record<string, unknown>>('/office/rooms', {
        method: 'POST',
        body: JSON.stringify(body),
      }),
    addFurniture: (body: Record<string, unknown>) =>
      request<Record<string, unknown>>('/office/furniture', {
        method: 'POST',
        body: JSON.stringify(body),
      }),
    path: (body: Record<string, number>) =>
      request<{ path: { x: number; y: number }[]; found: boolean }>('/office/path', {
        method: 'POST',
        body: JSON.stringify(body),
      }),
    statusMap: () =>
      request<{ status_to_activity: Record<string, string>; tool_hints: Record<string, string> }>(
        '/office/status-map',
      ),
  },
  meetings: {
    list: () =>
      request<{ id: number; title: string; topic: string; room_id?: number | null; status: string }[]>(
        '/meetings',
      ),
    get: (id: number) => request<Record<string, unknown>>(`/meetings/${id}`) as Promise<{
      id: number
      title: string
      topic: string
      status: string
      protocol: string
      decisions: string[]
      participants: { key: string; employee_id?: number | null }[]
      messages: { id: number; speaker_key: string; body: string }[]
      votes: {
        id: number
        question: string
        options: string[]
        ballots: Record<string, string>
        is_open: boolean
      }[]
    }>,
    create: (body: Record<string, unknown>) =>
      request<{ id: number; title: string; status: string; room_id?: number | null }>('/meetings', {
        method: 'POST',
        body: JSON.stringify(body),
      }),
    start: (id: number) =>
      request<{ id: number; status: string }>(`/meetings/${id}/start`, { method: 'POST' }),
    discuss: (id: number) =>
      request<{ messages: { id: number; speaker_key: string; body: string }[] }>(
        `/meetings/${id}/discuss`,
        { method: 'POST' },
      ),
    postMessage: (id: number, body: string) =>
      request<{ id: number }>(`/meetings/${id}/messages`, {
        method: 'POST',
        body: JSON.stringify({ body }),
      }),
    createVote: (id: number, body: { question: string; options: string[] }) =>
      request<{ id: number }>(`/meetings/${id}/votes`, {
        method: 'POST',
        body: JSON.stringify(body),
      }),
    ballot: (voteId: number, participant_key: string, option: string) =>
      request<Record<string, unknown>>(`/meetings/votes/${voteId}/ballot`, {
        method: 'POST',
        body: JSON.stringify({ participant_key, option }),
      }),
    decide: (id: number, decisions: string[]) =>
      request<Record<string, unknown>>(`/meetings/${id}/decide`, {
        method: 'POST',
        body: JSON.stringify({ decisions }),
      }),
    finish: (id: number, createTasks = true) =>
      request<{ meeting_id: number; task_ids: number[]; protocol: string }>(
        `/meetings/${id}/finish?create_tasks=${createTasks}`,
        { method: 'POST' },
      ),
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