export type TaskStatus =
  | 'offen'
  | 'geplant'
  | 'zugewiesen'
  | 'in_bearbeitung'
  | 'wartet_auf_rueckmeldung'
  | 'qualitaetskontrolle'
  | 'ueberarbeitung'
  | 'wartet_auf_freigabe'
  | 'abgeschlossen'
  | 'fehlgeschlagen'

export interface Department {
  id: number
  name: string
  description: string
  created_at: string
  updated_at: string
}

export interface Employee {
  id: number
  first_name: string
  last_name: string
  gender: string
  appearance: string
  avatar_url?: string | null
  sprite_config?: Record<string, string>
  personality: string
  position: string
  department_id?: number | null
  skills: string[]
  specializations: string[]
  experience_years: number
  virtual_salary: number
  work_hours: Record<string, unknown>
  system_prompt: string
  memory: unknown[]
  provider_id?: number | null
  model_name?: string | null
  permissions: Record<string, boolean>
  work_status: string
  is_active: boolean
  created_at: string
  updated_at: string
}

export interface Task {
  id: number
  title: string
  description: string
  status: TaskStatus
  priority: string
  department_id?: number | null
  assignee_id?: number | null
  project_id?: number | null
  parent_task_id?: number | null
  tags: string[]
  result_summary?: string | null
  created_at: string
  updated_at: string
  completed_at?: string | null
}

export interface Provider {
  id: number
  name: string
  provider_type: string
  base_url?: string | null
  is_enabled: boolean
  has_api_key: boolean
  settings: Record<string, unknown>
  created_at: string
  updated_at: string
}

export interface Dashboard {
  employee_count: number
  active_employees: number
  working_employees: number
  open_tasks: number
  completed_tasks: number
  failed_tasks: number
  queued_jobs: number
  running_jobs: number
  real_cost_usd_today: number
  virtual_cost_today: number
  tokens_today: number
  emergency_stop: boolean
  providers_configured: number
  providers_enabled: number
  system_resources: Record<string, unknown> & {
    cpu_percent: number
    ram_percent: number
    ram_used_gb: number
    ram_total_gb: number
    disk_percent: number
    disk_free_gb: number
    gpu?: {
      available: boolean
      message: string
      gpus: {
        name: string
        gpu_util_percent: number
        vram_used_mb: number
        vram_total_mb: number
      }[]
    }
    last_results?: { id: number; title: string; summary: string }[]
    recent_errors?: { id: number; error?: string | null; task_id?: number | null }[]
    unread_notifications?: number
  }
}

export interface ActionLog {
  id: number
  actor_type: string
  actor_id?: string | null
  action: string
  details: Record<string, unknown>
  created_at: string
}

export interface StatusOption {
  value: TaskStatus
  label: string
}

export interface ApiErrorDetail {
  code?: string
  message?: string
}