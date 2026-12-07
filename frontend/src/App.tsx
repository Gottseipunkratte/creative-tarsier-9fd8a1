import { useCallback, useEffect, useState } from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { api } from './api/client'
import { Layout } from './components/Layout'
import { useWebSocket } from './hooks/useWebSocket'
import { DashboardPage } from './pages/DashboardPage'
import { DepartmentsPage } from './pages/DepartmentsPage'
import { EmployeesPage } from './pages/EmployeesPage'
import { LogsPage } from './pages/LogsPage'
import { McpPage } from './pages/McpPage'
import { MeetingsPage } from './pages/MeetingsPage'
import { MessengerPage } from './pages/MessengerPage'
import { OfficePage } from './pages/OfficePage'
import { ProvidersPage } from './pages/ProvidersPage'
import { TasksPage } from './pages/TasksPage'
import { ToolsPage } from './pages/ToolsPage'

export default function App() {
  const [refreshKey, setRefreshKey] = useState(0)
  const [emergency, setEmergency] = useState(false)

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
      event.type === 'meeting.message'
    ) {
      bump()
    }
    if (event.type === 'emergency_stop') {
      const payload = event.payload as { active?: boolean }
      setEmergency(Boolean(payload?.active))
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
          <Route path="/tools" element={<ToolsPage refreshKey={refreshKey} />} />
          <Route path="/messenger" element={<MessengerPage refreshKey={refreshKey} />} />
          <Route path="/meetings" element={<MeetingsPage refreshKey={refreshKey} />} />
          <Route path="/office" element={<OfficePage />} />
          <Route path="/mcp" element={<McpPage refreshKey={refreshKey} />} />
          <Route path="/providers" element={<ProvidersPage refreshKey={refreshKey} />} />
          <Route path="/logs" element={<LogsPage refreshKey={refreshKey} />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
    </BrowserRouter>
  )
}