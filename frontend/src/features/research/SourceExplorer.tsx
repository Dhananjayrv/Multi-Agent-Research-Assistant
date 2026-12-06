import { useParams } from 'react-router-dom'
import { useState } from 'react'
import { Card, CardContent } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Badge } from '@/components/ui/badge'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { ScrollArea } from '@/components/ui/scroll-area'
import { ExternalLink, FileText, Globe, Database, Eye, Search, Filter, Download } from 'lucide-react'
import { cn } from '@/lib/utils'

const mockSources = [
  { id: 1, title: "GitHub Copilot Impact Study 2024", url: "https://github.blog/2024/01/15/copilot-study", type: "web", credibility: 0.95, snippet: "Study of 5000 developers shows 55% faster task completion...", date: "2024-01-15" },
  { id: 2, title: "AI in Software Engineering: A Systematic Review", url: "https://arxiv.org/abs/2401.12345", type: "academic", credibility: 0.92, snippet: "Comprehensive review of 200 papers on AI-assisted development...", date: "2024-02-20" },
  { id: 3, title: "State of AI in Development 2024", url: "https://stackoverflow.co/labs/ai-2024", type: "survey", credibility: 0.88, snippet: "Survey of 89,000 developers reveals adoption trends...", date: "2024-03-10" },
  { id: 4, title: "Internal Benchmark: CodeWhisperer vs Copilot", url: "internal://benchmarks/2024-q1", type: "document", credibility: 0.90, snippet: "Internal benchmarking of 10 AI coding assistants...", date: "2024-01-30" },
  { id: 5, title: "Microsoft Research: AI Pair Programming", url: "https://microsoft.com/research/ai-pair", type: "academic", credibility: 0.94, snippet: "Longitudinal study of pair programming with AI...", date: "2024-02-05" },
  { id: 6, title: "Security Analysis of AI-Generated Code", url: "https://arxiv.org/abs/2402.56789", type: "academic", credibility: 0.91, snippet: "Analysis of vulnerability patterns in AI-generated code...", date: "2024-02-28" },
]

export function SourceExplorer() {
  const { id } = useParams()
  const [searchQuery, setSearchQuery] = useState('')
  const [activeTab, setActiveTab] = useState('all')
  const [filterType, setFilterType] = useState('all')

  const tabs = ['all', 'web', 'academic', 'document', 'survey']

  const filteredSources = mockSources.filter(source => {
    const matchesSearch = source.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
                         source.snippet.toLowerCase().includes(searchQuery.toLowerCase())
    const matchesType = filterType === 'all' || source.type === filterType
    return matchesSearch && matchesType
  })

  return (
    <div className="flex flex-col h-full max-w-6xl mx-auto w-full p-4 md:p-6 space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Source Explorer</h1>
          <p className="text-muted-foreground mt-1">Research ID: {id} • {mockSources.length} sources</p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" size="sm">
            <Download className="h-4 w-4 mr-2" />
            Export Sources
          </Button>
        </div>
      </div>

      <Card>
        <CardContent className="pt-6">
          <div className="space-y-4">
            <div className="flex gap-4">
              <div className="relative flex-1">
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
                <Input
                  placeholder="Search sources..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="pl-10"
                />
              </div>
              <div className="relative">
                <Filter className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
                <select
                  value={filterType}
                  onChange={(e) => setFilterType(e.target.value)}
                  className="pl-10 pr-8 appearance-none bg-background border border-input rounded-md h-10"
                >
                  <option value="all">All Types</option>
                  <option value="web">Web</option>
                  <option value="academic">Academic</option>
                  <option value="document">Document</option>
                  <option value="survey">Survey</option>
                </select>
              </div>
            </div>

            <Tabs value={activeTab} onValueChange={setActiveTab} className="space-y-4">
              <TabsList>
                {tabs.map((tab) => (
                  <TabsTrigger key={tab} value={tab}>
                    {tab.charAt(0).toUpperCase() + tab.slice(1)}
                    {tab !== 'all' && (
                      <Badge variant="secondary" className="ml-2">
                        {mockSources.filter(s => s.type === tab).length}
                      </Badge>
                    )}
                  </TabsTrigger>
                ))}
              </TabsList>

              <TabsContent value={activeTab}>
                <ScrollArea className="h-[500px]">
                  <div className="space-y-3 p-2">
                    {filteredSources.map((source) => (
                      <div key={source.id} className="p-4 rounded-lg border bg-background/50 hover:bg-background transition-colors">
                        <div className="flex items-start gap-4">
                          <div className={cn(
                            'flex-shrink-0 w-12 h-12 rounded-lg flex items-center justify-center',
                            source.type === 'web' && 'bg-blue-100 dark:bg-blue-900/30',
                            source.type === 'academic' && 'bg-purple-100 dark:bg-purple-900/30',
                            source.type === 'document' && 'bg-green-100 dark:bg-green-900/30',
                            source.type === 'survey' && 'bg-orange-100 dark:bg-orange-900/30'
                          )}>
                            {source.type === 'web' && <Globe className="h-6 w-6" />}
                            {source.type === 'academic' && <Database className="h-6 w-6" />}
                            {source.type === 'document' && <FileText className="h-6 w-6" />}
                            {source.type === 'survey' && <FileText className="h-6 w-6" />}
                          </div>
                          <div className="flex-1 min-w-0">
                            <div className="flex items-start justify-between gap-2">
                              <h4 className="font-medium truncate">{source.title}</h4>
                              <Badge variant="outline" className="text-xs capitalize">{source.type}</Badge>
                            </div>
                            <p className="text-sm text-muted-foreground mt-1 line-clamp-2">{source.snippet}</p>
                            <div className="flex items-center gap-4 mt-2 text-xs text-muted-foreground">
                              <span>Credibility: {Math.round(source.credibility * 100)}%</span>
                              <span>{new Date(source.date).toLocaleDateString()}</span>
                            </div>
                          </div>
                          <div className="flex items-center gap-1">
                            <Button variant="ghost" size="icon" onClick={() => window.open(source.url, '_blank')}>
                              <ExternalLink className="h-4 w-4" />
                            </Button>
                            <Button variant="ghost" size="icon">
                              <Eye className="h-4 w-4" />
                            </Button>
                          </div>
                        </div>
                      </div>
                    ))}
                    {filteredSources.length === 0 && (
                      <div className="text-center py-12 text-muted-foreground">
                        No sources found matching your criteria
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