import { useCallback, useEffect, useState } from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { api } from './api/client'
import { Layout } from './components/Layout'
import { useWebSocket } from './hooks/useWebSocket'
import { notifyDesktop, useDesktopNotifications } from './hooks/useDesktopNotifications'
import { AutomationPage } from './pages/AutomationPage'
import { BackupPage } from './pages/BackupPage'
import { BrainPage } from './pages/BrainPage'
import { DashboardPage } from './pages/DashboardPage'
import { DepartmentsPage } from './pages/DepartmentsPage'
import { EconomyPage } from './pages/EconomyPage'
import { EmployeesPage } from './pages/EmployeesPage'
import { LogsPage } from './pages/LogsPage'
import { McpPage } from './pages/McpPage'
import { MeetingsPage } from './pages/MeetingsPage'
import { MessengerPage } from './pages/MessengerPage'
import { OfficePage } from './pages/OfficePage'
import { PresetsPage } from './pages/PresetsPage'
import { ProjectsPage } from './pages/ProjectsPage'
import { ProvidersPage } from './pages/ProvidersPage'
import { TasksPage } from './pages/TasksPage'
import { ToolsPage } from './pages/ToolsPage'
import { VoicePage } from './pages/VoicePage'

export default function App() {
  const [refreshKey, setRefreshKey] = useState(0)
  const [emergency, setEmergency] = useState(false)
  useDesktopNotifications(true)

  const bump = useCallback(() => setRefreshKey((value) => value + 1), [])

  const { connected } = useWebSocket((event) => {
    if (
      event.type === 'dashboard.updated' ||
      event.type === 'task.updated' ||
      event.type === 'job.completed' ||
      event.type === 'job.failed' ||
      event.type === 'job.queued' ||
      event.type === 'job.running' ||
      event.type === 'employee.status' ||
      event.type === 'action.logged' ||
      event.type === 'cost.recorded' ||
      event.type === 'approval.requested' ||
      event.type === 'approval.decided' ||
      event.type === 'tool.invoked' ||
      event.type === 'messenger.message' ||
      event.type === 'office.presence' ||
      event.type === 'office.layout' ||
      event.type === 'meeting.updated' ||
      event.type === 'meeting.message' ||
      event.type === 'brain.updated' ||
      event.type === 'automation.ran' ||
      event.type === 'notification.created' ||
      event.type === 'project.updated'
    ) {
      bump()
    }
    if (event.type === 'notification.created' || event.type === 'approval.requested') {
      const payload = event.payload as { title?: string; desktop?: boolean; tool?: string }
      notifyDesktop(
        payload.title || (event.type === 'approval.requested' ? 'Freigabe erforderlich' : 'Benachrichtigung'),
        payload.tool ? `Tool: ${payload.tool}` : undefined,
      )
    }
    if (event.type === 'emergency_stop') {
      const payload = event.payload as { active?: boolean }
      setEmergency(Boolean(payload?.active))
      notifyDesktop(payload?.active ? 'Not-Aus aktiv' : 'Not-Aus aufgehoben')
      bump()
    }
  })

  useEffect(() => {
    api.system.emergency().then((result) => setEmergency(result.active)).catch(() => undefined)
  }, [refreshKey])

  const onToggleEmergency = async () => {
    const result = await api.system.setEmergency(!emergency)
    setEmergency(result.active)
    bump()
  }

  return (
    <BrowserRouter>
      <Routes>
        <Route
          element={
            <Layout
              connected={connected}
              emergency={emergency}
              onToggleEmergency={onToggleEmergency}
            />
          }
        >
          <Route path="/" element={<DashboardPage refreshKey={refreshKey} />} />
          <Route path="/employees" element={<EmployeesPage refreshKey={refreshKey} />} />
          <Route path="/departments" element={<DepartmentsPage refreshKey={refreshKey} />} />
          <Route path="/tasks" element={<TasksPage refreshKey={refreshKey} />} />
          <Route path="/projects" element={<ProjectsPage refreshKey={refreshKey} />} />
          <Route path="/tools" element={<ToolsPage refreshKey={refreshKey} />} />
          <Route path="/messenger" element={<MessengerPage refreshKey={refreshKey} />} />
          <Route path="/meetings" element={<MeetingsPage refreshKey={refreshKey} />} />
          <Route path="/office" element={<OfficePage />} />
          <Route path="/brain" element={<BrainPage refreshKey={refreshKey} />} />
          <Route path="/automation" element={<AutomationPage refreshKey={refreshKey} />} />
          <Route path="/economy" element={<EconomyPage refreshKey={refreshKey} />} />
          <Route path="/voice" element={<VoicePage refreshKey={refreshKey} />} />
          <Route path="/presets" element={<PresetsPage refreshKey={refreshKey} />} />
          <Route path="/backup" element={<BackupPage refreshKey={refreshKey} />} />
          <Route path="/mcp" element={<McpPage refreshKey={refreshKey} />} />
          <Route path="/providers" element={<ProvidersPage refreshKey={refreshKey} />} />
          <Route path="/logs" element={<LogsPage refreshKey={refreshKey} />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
    </BrowserRouter>
  )
}