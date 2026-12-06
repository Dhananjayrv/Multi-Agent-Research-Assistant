import { useParams } from 'react-router-dom'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Progress } from '@/components/ui/progress'
import { ScrollArea } from '@/components/ui/scroll-area'
import { Button } from '@/components/ui/button'
import { Search, FileText, Brain, CheckCircle, Loader2, AlertCircle, Eye, ExternalLink } from 'lucide-react'

const agentSteps = [
  { id: 'planner', name: 'Planner', icon: Brain, description: 'Creating research plan' },
  { id: 'web_researcher', name: 'Web Researcher', icon: Search, description: 'Searching web sources' },
  { id: 'doc_researcher', name: 'Document Researcher', icon: FileText, description: 'Analyzing documents' },
  { id: 'technical', name: 'Technical Specialist', icon: Brain, description: 'Technical analysis' },
  { id: 'academic', name: 'Academic Specialist', icon: Brain, description: 'Academic sources' },
  { id: 'critic', name: 'Critic', icon: AlertCircle, description: 'Reviewing findings' },
  { id: 'reflector', name: 'Reflector', icon: Brain, description: 'Synthesizing insights' },
  { id: 'fact_checker', name: 'Fact Checker', icon: CheckCircle, description: 'Verifying claims' },
  { id: 'writer', name: 'Writer', icon: FileText, description: 'Generating report' },
]

const statuses = ['pending', 'running', 'completed', 'failed'] as const
type Status = typeof statuses[number]

interface AgentStatus {
  id: string
  status: Status
  progress: number
  currentTask?: string
}

const mockStatuses: Record<string, AgentStatus> = {
  planner: { id: 'planner', status: 'completed', progress: 100, currentTask: 'Research plan created' },
  web_researcher: { id: 'web_researcher', status: 'completed', progress: 100, currentTask: 'Found 15 sources' },
  doc_researcher: { id: 'doc_researcher', status: 'running', progress: 65, currentTask: 'Analyzing document 3 of 5' },
  technical: { id: 'technical', status: 'pending', progress: 0 },
  academic: { id: 'academic', status: 'pending', progress: 0 },
  critic: { id: 'critic', status: 'pending', progress: 0 },
  reflector: { id: 'reflector', status: 'pending', progress: 0 },
  fact_checker: { id: 'fact_checker', status: 'pending', progress: 0 },
  writer: { id: 'writer', status: 'pending', progress: 0 },
}

function getStatusIcon(status: Status) {
  switch (status) {
    case 'completed':
      return <CheckCircle className="h-5 w-5 text-green-500" />
    case 'running':
      return <Loader2 className="h-5 w-5 text-blue-500 animate-spin" />
    case 'failed':
      return <AlertCircle className="h-5 w-5 text-red-500" />
    default:
      return <div className="h-5 w-5 text-muted-foreground" />
  }
}

function getStatusBadge(status: Status) {
  switch (status) {
    case 'completed':
      return <Badge variant="success">Completed</Badge>
    case 'running':
      return <Badge variant="default">Running</Badge>
    case 'failed':
      return <Badge variant="destructive">Failed</Badge>
    default:
      return <Badge variant="secondary">Pending</Badge>
  }
}

export function LiveDashboard() {
  const { id } = useParams()
  const overallProgress = Object.values(mockStatuses).reduce((acc, s) => acc + s.progress, 0) / Object.keys(mockStatuses).length

  return (
    <div className="flex flex-col h-full max-w-6xl mx-auto w-full p-4 md:p-6 space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Live Research Dashboard</h1>
          <p className="text-muted-foreground mt-1">Research ID: {id}</p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" size="sm">
            <Eye className="h-4 w-4 mr-2" />
            View Report
          </Button>
          <Button variant="outline" size="sm">
            <ExternalLink className="h-4 w-4 mr-2" />
            Open in New Tab
          </Button>
        </div>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Overall Progress</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex items-center gap-4">
            <Progress value={Math.round(overallProgress)} className="flex-1 h-4" />
            <span className="font-mono text-lg font-semibold">{Math.round(overallProgress)}%</span>
          </div>
          <div className="text-sm text-muted-foreground">
            {Object.values(mockStatuses).filter(s => s.status === 'completed').length} of {Object.keys(mockStatuses).length} agents completed
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">Agent Pipeline</CardTitle>
        </CardHeader>
        <CardContent>
          <ScrollArea className="h-[500px]">
            <div className="space-y-4">
              {agentSteps.map((agent) => {
                const status = mockStatuses[agent.id]
                return (
                  <div key={agent.id} className="flex items-start gap-4 p-4 rounded-lg border bg-background/50">
                    <div className="flex-shrink-0 flex items-center justify-center w-12 h-12 rounded-lg bg-primary/10">
                      <agent.icon className="h-6 w-6 text-primary" />
                    </div>
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center justify-between">
                        <div>
                          <h3 className="font-semibold">{agent.name}</h3>
                          <p className="text-sm text-muted-foreground">{agent.description}</p>
                        </div>
                        <div className="flex items-center gap-3">
                          {getStatusBadge(status.status)}
                          {getStatusIcon(status.status)}
                        </div>
                      </div>
                      {status.currentTask && (
                        <p className="mt-2 text-sm text-muted-foreground">{status.currentTask}</p>
                      )}
                      <Progress value={status.progress} className="mt-2 h-2" />
                    </div>
                  </div>
                )
              })}
            </div>
          </ScrollArea>
        </CardContent>
      </Card>

      <div className="text-center text-sm text-muted-foreground">
        Auto-refreshing every 5 seconds • <Button variant="ghost" size="sm" onClick={() => window.location.reload()}>Refresh Now</Button>
      </div>
    </div>
  )
}