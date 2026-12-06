import { Card, CardContent } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { ScrollArea } from '@/components/ui/scroll-area'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Input } from '@/components/ui/input'
import { Search, Clock, FileText, Eye, Download, Delete, Filter } from 'lucide-react'
import { cn } from '@/lib/utils'
import { useState } from 'react'

const mockHistory = [
  { id: '1', query: 'Impact of AI on software development productivity', status: 'completed', createdAt: '2024-03-15T10:30:00Z', duration: '8m 32s', sources: 23, agents: 9 },
  { id: '2', query: 'Best practices for microservices architecture', status: 'completed', createdAt: '2024-03-14T14:22:00Z', duration: '12m 15s', sources: 31, agents: 9 },
  { id: '3', query: 'Quantum computing applications in cryptography', status: 'completed', createdAt: '2024-03-13T09:15:00Z', duration: '15m 47s', sources: 18, agents: 9 },
  { id: '4', query: 'Rust vs Go for backend services in 2024', status: 'failed', createdAt: '2024-03-12T16:45:00Z', duration: '3m 21s', sources: 0, agents: 3 },
  { id: '5', query: 'Kubernetes security hardening guide', status: 'completed', createdAt: '2024-03-11T11:20:00Z', duration: '10m 08s', sources: 27, agents: 9 },
  { id: '6', query: 'Machine learning model deployment patterns', status: 'completed', createdAt: '2024-03-10T13:30:00Z', duration: '11m 55s', sources: 25, agents: 9 },
]

export function History() {
  const [searchQuery, setSearchQuery] = useState('')
  const [statusFilter, setStatusFilter] = useState('all')
  const [activeTab, setActiveTab] = useState('recent')

  const filteredHistory = mockHistory.filter(item => {
    const matchesSearch = item.query.toLowerCase().includes(searchQuery.toLowerCase())
    const matchesStatus = statusFilter === 'all' || item.status === statusFilter
    return matchesSearch && matchesStatus
  })

  return (
    <div className="flex flex-col h-full max-w-6xl mx-auto w-full p-4 md:p-6 space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Research History</h1>
          <p className="text-muted-foreground mt-1">{mockHistory.length} research projects</p>
        </div>
      </div>

      <Card>
        <CardContent className="pt-6">
          <div className="space-y-4">
            <div className="flex gap-4">
              <div className="relative flex-1">
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
                <Input
                  placeholder="Search history..."
                  value={searchQuery}
                  onChange={(e: React.ChangeEvent<HTMLInputElement>) => setSearchQuery(e.target.value)}
                  className="pl-10"
                />
              </div>
              <div className="relative">
                <Filter className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
                <select
                  value={statusFilter}
                  onChange={(e: React.ChangeEvent<HTMLSelectElement>) => setStatusFilter(e.target.value)}
                  className="pl-10 pr-8 appearance-none bg-background border border-input rounded-md h-10"
                >
                  <option value="all">All Status</option>
                  <option value="completed">Completed</option>
                  <option value="failed">Failed</option>
                  <option value="running">Running</option>
                </select>
              </div>
            </div>

            <Tabs value={activeTab} onValueChange={setActiveTab}>
              <TabsList>
                <TabsTrigger value="recent">Recent</TabsTrigger>
                <TabsTrigger value="completed">Completed</TabsTrigger>
                <TabsTrigger value="failed">Failed</TabsTrigger>
              </TabsList>

              <TabsContent value={activeTab}>
                <ScrollArea className="h-[500px]">
                  <div className="space-y-3 p-2">
                    {filteredHistory.map((item) => (
                      <Card key={item.id} className="hover:shadow-md transition-shadow">
                        <CardContent className="pt-4 pb-4">
                          <div className="flex items-start gap-4">
                            <div className={cn(
                              'flex-shrink-0 w-12 h-12 rounded-lg flex items-center justify-center',
                              item.status === 'completed' && 'bg-green-100 dark:bg-green-900/30',
                              item.status === 'failed' && 'bg-red-100 dark:bg-red-900/30',
                              item.status === 'running' && 'bg-blue-100 dark:bg-blue-900/30'
                            )}>
                              {item.status === 'completed' && <FileText className="h-6 w-6 text-green-600 dark:text-green-400" />}
                              {item.status === 'failed' && <FileText className="h-6 w-6 text-red-600 dark:text-red-400" />}
                              {item.status === 'running' && <Clock className="h-6 w-6 text-blue-600 dark:text-blue-400 animate-spin" />}
                            </div>
                            <div className="flex-1 min-w-0">
                              <div className="flex items-start justify-between gap-2">
                                <h4 className="font-medium truncate">{item.query}</h4>
                                <Badge variant={item.status === 'completed' ? 'success' : item.status === 'failed' ? 'destructive' : 'default'}>
                                  {item.status}
                                </Badge>
                              </div>
                              <p className="text-sm text-muted-foreground mt-1">
                                {new Date(item.createdAt).toLocaleDateString()} at {new Date(item.createdAt).toLocaleTimeString()}
                              </p>
                              <div className="flex items-center gap-4 mt-2 text-xs text-muted-foreground">
                                <span className="flex items-center gap-1"><Clock className="h-3 w-3" /> {item.duration}</span>
                                <span className="flex items-center gap-1"><FileText className="h-3 w-3" /> {item.sources} sources</span>
                                <span className="flex items-center gap-1">9 agents</span>
                              </div>
                            </div>
                            <div className="flex items-center gap-2">
                              <Button variant="ghost" size="icon">
                                <Eye className="h-4 w-4" />
                              </Button>
                              <Button variant="ghost" size="icon">
                                <Download className="h-4 w-4" />
                              </Button>
                              <Button variant="ghost" size="icon" className="text-destructive hover:text-destructive hover:bg-destructive/10">
                                <Delete className="h-4 w-4" />
                              </Button>
                            </div>
                          </div>
                        </CardContent>
                      </Card>
                    ))}
                    {filteredHistory.length === 0 && (
                      <div className="text-center py-12 text-muted-foreground">
                        No research projects found
                      </div>
                    )}
                  </div>
                </ScrollArea>
              </TabsContent>
            </Tabs>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}