import { Routes, Route } from 'react-router-dom'
import { Toaster } from 'sonner'
import { Sidebar } from '@/components/layout/Sidebar'
import { Header } from '@/components/layout/Header'
import { ResearchWorkspace } from '@/features/research/ResearchWorkspace'
import { LiveDashboard } from '@/features/research/LiveDashboard'
import { ReportViewer } from '@/features/research/ReportViewer'
import { SourceExplorer } from '@/features/research/SourceExplorer'
import { History } from '@/features/history/History'
import { DocumentLibrary } from '@/features/documents/DocumentLibrary'
import { Settings } from '@/features/settings/Settings'
import { AuthProvider, useAuth } from '@/hooks/useAuth'

function AppRoutes() {
  return (
    <Routes>
      <Route path="/" element={<ResearchWorkspace />} />
      <Route path="/research/:id/live" element={<LiveDashboard />} />
      <Route path="/research/:id/report" element={<ReportViewer />} />
      <Route path="/research/:id/sources" element={<SourceExplorer />} />
      <Route path="/history" element={<History />} />
      <Route path="/documents" element={<DocumentLibrary />} />
      <Route path="/settings" element={<Settings />} />
    </Routes>
  )
}

function AppLayout() {
  const { user } = useAuth()

  return (
    <div className="min-h-screen bg-background flex">
      <Sidebar />
      <div className="flex-1 flex flex-col min-w-0">
        <Header user={user} />
        <main className="flex-1 overflow-auto p-4 md:p-6">
          <AppRoutes />
        </main>
      </div>
    </div>
  )
}

export default function App() {
  return (
    <AuthProvider>
      <AppLayout />
      <Toaster position="top-right" />
    </AuthProvider>
  )
}