export const STATUS_TO_ACTIVITY: Record<string, string> = {
  idle: 'waiting',
  working: 'working',
  meeting: 'meeting',
  waiting: 'waiting',
  break: 'break',
  error: 'error',
  stopped: 'waiting',
}

export const TOOL_ACTIVITY_HINTS: Record<string, string> = {
  'files.write': 'writing',
  'docs.pdf': 'documents',
  'docs.docx': 'documents',
  'docs.xlsx': 'documents',
  'docs.pptx': 'documents',
  'terminal.run': 'working',
  'git.commit': 'working',
  'web.search': 'writing',
  messenger: 'phone',
}

export function activityForStatus(workStatus: string, lastTool?: string | null): string {
  if (lastTool) {
    for (const [key, activity] of Object.entries(TOOL_ACTIVITY_HINTS)) {
      if (lastTool.startsWith(key) || lastTool.includes(key)) return activity
    }
  }
  return STATUS_TO_ACTIVITY[workStatus] || 'waiting'
}

export const ACTIVITY_LABELS: Record<string, string> = {
  waiting: 'Wartet',
  working: 'Arbeitet am Computer',
  writing: 'Schreibt',
  phone: 'Telefoniert',
  meeting: 'Besprechung',
  walking: 'Unterwegs',
  break: 'Pause',
  documents: 'Dokumente',
  error: 'Fehler',
}