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
    uploadAvatar: async (id: number, file: File) => {
      const form = new FormData()
      form.append('file', file)
      const response = await fetch(`${API}/employees/${id}/avatar`, { method: 'POST', body: form })
      if (!response.ok) throw Object.assign(new Error('API-Fehler'), { status: response.status })
      return response.json() as Promise<Employee>
    },
    updateSprite: (id: number, body: Record<string, string>) =>
      request<Employee>(`/employees/${id}/sprite`, { method: 'PUT', body: JSON.stringify(body) }),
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
  brain: {
    list: () => request<Record<string, unknown>[]>('/brain'),
    create: (body: Record<string, unknown>) =>
      request<Record<string, unknown>>('/brain', { method: 'POST', body: JSON.stringify(body) }),
    search: (q: string) =>
      request<Record<string, unknown>[]>(`/brain/search?q=${encodeURIComponent(q)}`),
    personal: (employeeId: number) =>
      request<Record<string, unknown>[]>(`/brain/personal/${employeeId}`),
  },
  automation: {
    enabled: () => request<{ enabled: boolean }>('/automation/enabled'),
    setEnabled: (enabled: boolean) =>
      request<{ enabled: boolean }>('/automation/enabled', {
        method: 'POST',
        body: JSON.stringify({ enabled }),
      }),
    jobs: () => request<Record<string, unknown>[]>('/automation/jobs') as Promise<
      {
        id: number
        name: string
        job_type: string
        cron_expr: string
        is_enabled: boolean
        is_paused: boolean
        run_count: number
        last_error?: string | null
        next_run_at?: string | null
      }[]
    >,
    createJob: (body: Record<string, unknown>) =>
      request<Record<string, unknown>>('/automation/jobs', {
        method: 'POST',
        body: JSON.stringify(body),
      }),
    pause: (id: number) =>
      request<Record<string, unknown>>(`/automation/jobs/${id}/pause`, { method: 'POST' }),
    resume: (id: number) =>
      request<Record<string, unknown>>(`/automation/jobs/${id}/resume`, { method: 'POST' }),
    disable: (id: number) =>
      request<{ status: string }>(`/automation/jobs/${id}`, { method: 'DELETE' }),
    reports: () =>
      request<{ id: number; report_date: string; summary: string }[]>('/automation/reports/daily'),
    runDaily: () =>
      request<Record<string, unknown>>('/automation/reports/daily/run', { method: 'POST' }),
  },
  economy: {
    summary: () =>
      request<{
        enabled: boolean
        balance: number
        company_level: number
        satisfaction: number
        by_type: Record<string, number>
        note: string
      }>('/economy/summary'),
    setEnabled: (enabled: boolean) =>
      request<Record<string, unknown>>('/economy/enabled', {
        method: 'POST',
        body: JSON.stringify({ enabled }),
      }),
    ledger: () =>
      request<{ id: number; entry_type: string; amount: number; description: string }[]>(
        '/economy/ledger',
      ),
    addLedger: (body: Record<string, unknown>) =>
      request<Record<string, unknown>>('/economy/ledger', {
        method: 'POST',
        body: JSON.stringify(body),
      }),
    paySalaries: () =>
      request<{ paid_entries: number[]; count: number }>('/economy/salaries', { method: 'POST' }),
  },
  notifications: {
    list: (unreadOnly = false) =>
      request<
        { id: number; level: string; title: string; body: string; is_read: boolean }[]
      >(`/notifications${unreadOnly ? '?unread_only=true' : ''}`),
    markRead: (id: number) =>
      request<Record<string, unknown>>(`/notifications/${id}/read`, { method: 'POST' }),
  },
  voice: {
    status: () =>
      request<{
        recording_supported: boolean
        transcription: { available: boolean; engine?: string | null; message?: string }
      }>('/voice/status'),
    list: () =>
      request<
        {
          id: number
          sender_key: string
          duration_ms: number
          transcript?: string | null
          transcription_status: string
        }[]
      >('/voice'),
    upload: async (blob: Blob, sender_key = 'ceo') => {
      const form = new FormData()
      form.append('file', blob, 'recording.webm')
      form.append('sender_key', sender_key)
      form.append('duration_ms', '0')
      const response = await fetch(`${API}/voice`, { method: 'POST', body: form })
      if (!response.ok) {
        throw Object.assign(new Error('API-Fehler'), { status: response.status })
      }
      return response.json()
    },
  },
  presets: {
    rtx2080ti: () => request<Record<string, unknown>>('/presets/rtx-2080-ti'),
  },
  backup: {
    list: () =>
      request<{ filename: string; size_bytes: number; modified_at?: string }[]>('/backup'),
    create: (label?: string) =>
      request<{ filename: string; size_bytes: number; note?: string }>('/backup', {
        method: 'POST',
        body: JSON.stringify({ label }),
      }),
    restore: (filename: string) =>
      request<{ restored: string; note?: string }>('/backup/restore', {
        method: 'POST',
        body: JSON.stringify({ filename }),
      }),
  },
  projects: {
    list: () =>
      request<
        {
          id: number
          name: string
          description: string
          status: string
          progress_percent: number
          deadline?: string | null
        }[]
      >('/projects'),
    create: (body: Record<string, unknown>) =>
      request<{ id: number; name: string }>('/projects', {
        method: 'POST',
        body: JSON.stringify(body),
      }),
    get: (id: number) => request<Record<string, unknown>>(`/projects/${id}`) as Promise<{
      id: number
      name: string
      description: string
      status: string
      progress_percent: number
      deadline?: string | null
      tasks: {
        id: number
        title: string
        status: string
        parent_task_id?: number | null
        deadline?: string | null
        progress_percent: number
      }[]
      milestones: { id: number; title: string; is_done: boolean; due_at?: string | null }[]
      dependencies_blocking: { task_id: number; blocked_by: number; blocker_title: string }[]
      changes: { id: number; change_type: string; summary: string; created_at?: string }[]
      issues: { id: number; title: string; severity: string; status: string }[]
      files: { path: string; size: number }[]
    }>,
    addMilestone: (id: number, body: Record<string, unknown>) =>
      request<Record<string, unknown>>(`/projects/${id}/milestones`, {
        method: 'POST',
        body: JSON.stringify(body),
      }),
    addDependency: (body: { task_id: number; depends_on_task_id: number }) =>
      request<Record<string, unknown>>('/projects/dependencies', {
        method: 'POST',
        body: JSON.stringify(body),
      }),
    addIssue: (id: number, body: Record<string, unknown>) =>
      request<Record<string, unknown>>(`/projects/${id}/issues`, {
        method: 'POST',
        body: JSON.stringify(body),
      }),
    statusReport: (id: number) =>
      request<{ summary: string; progress_percent: number }>(`/projects/${id}/status-report`, {
        method: 'POST',
      }),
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