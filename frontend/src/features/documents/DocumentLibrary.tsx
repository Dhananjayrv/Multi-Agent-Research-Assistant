import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Badge } from '@/components/ui/badge'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { ScrollArea } from '@/components/ui/scroll-area'
import { Search, Upload, FileText, FileSpreadsheet, FileImage, Eye, Download, Delete, Filter } from 'lucide-react'
import { useState } from 'react'

const mockDocuments = [
  { id: '1', name: 'AI Productivity Study 2024.pdf', type: 'pdf', size: '2.4 MB', uploadedAt: '2024-03-15T10:30:00Z', status: 'indexed', pages: 45 },
  { id: '2', name: 'Microservices Architecture Guide.docx', type: 'docx', size: '1.8 MB', uploadedAt: '2024-03-14T14:22:00Z', status: 'indexed', pages: 32 },
  { id: '3', name: 'Quantum Computing Research.xlsx', type: 'xlsx', size: '5.2 MB', uploadedAt: '2024-03-13T09:15:00Z', status: 'processing', pages: 120 },
  { id: '4', name: 'Rust vs Go Benchmark Results.pdf', type: 'pdf', size: '3.1 MB', uploadedAt: '2024-03-12T16:45:00Z', status: 'indexed', pages: 28 },
  { id: '5', name: 'Kubernetes Security Checklist.md', type: 'md', size: '120 KB', uploadedAt: '2024-03-11T11:20:00Z', status: 'indexed', pages: 15 },
  { id: '6', name: 'ML Deployment Patterns.png', type: 'png', size: '890 KB', uploadedAt: '2024-03-10T13:30:00Z', status: 'failed', pages: 1 },
]

function getFileIcon(type: string) {
  switch (type) {
    case 'pdf': return <FileText className="h-6 w-6 text-red-500" />
    case 'docx': return <FileText className="h-6 w-6 text-blue-500" />
    case 'xlsx': return <FileSpreadsheet className="h-6 w-6 text-green-500" />
    case 'png': case 'jpg': case 'jpeg': return <FileImage className="h-6 w-6 text-purple-500" />
    default: return <FileText className="h-6 w-6" />
  }
}

function getStatusBadge(status: string) {
  switch (status) {
    case 'indexed': return <Badge variant="success">Indexed</Badge>
    case 'processing': return <Badge variant="default">Processing</Badge>
    case 'failed': return <Badge variant="destructive">Failed</Badge>
    default: return <Badge variant="secondary">Unknown</Badge>
  }
}

export function DocumentLibrary() {
  const [searchQuery, setSearchQuery] = useState('')
  const [activeTab, setActiveTab] = useState('all')
  const [isUploading, setIsUploading] = useState(false)

  const tabs = ['all', 'pdf', 'docx', 'xlsx', 'other']

  const filteredDocuments = mockDocuments.filter(doc => {
    const matchesSearch = doc.name.toLowerCase().includes(searchQuery.toLowerCase())
    const matchesType = activeTab === 'all' || 
      (activeTab === 'other' ? !['pdf', 'docx', 'xlsx'].includes(doc.type) : doc.type === activeTab)
    return matchesSearch && matchesType
  })

  return (
    <div className="flex flex-col h-full max-w-6xl mx-auto w-full p-4 md:p-6 space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Document Library</h1>
          <p className="text-muted-foreground mt-1">{mockDocuments.length} documents • {mockDocuments.filter(d => d.status === 'indexed').length} indexed</p>
        </div>
        <Button onClick={() => setIsUploading(true)}>
          <Upload className="h-4 w-4 mr-2" />
          Upload Document
        </Button>
      </div>

      <Card>
        <CardContent className="pt-6">
          <div className="space-y-4">
            <div className="flex gap-4">
              <div className="relative flex-1">
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
                <Input
                  placeholder="Search documents..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="pl-10"
                />
              </div>
              <div className="relative">
                <Filter className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
                <select
                  value={activeTab}
                  onChange={(e) => setActiveTab(e.target.value)}
                  className="pl-10 pr-8 appearance-none bg-background border border-input rounded-md h-10"
                >
                  {tabs.map(tab => (
                    <option key={tab} value={tab}>{tab.charAt(0).toUpperCase() + tab.slice(1)}</option>
                  ))}
                </select>
              </div>
            </div>

            <Tabs value={activeTab} onValueChange={setActiveTab}>
              <TabsList>
                {tabs.map((tab) => (
                  <TabsTrigger key={tab} value={tab}>
                    {tab.charAt(0).toUpperCase() + tab.slice(1)}
                    {tab !== 'all' && (
                      <Badge variant="secondary" className="ml-2">
                        {mockDocuments.filter(d => 
                          tab === 'other' ? !['pdf', 'docx', 'xlsx'].includes(d.type) : d.type === tab
                        ).length}
                      </Badge>
                    )}
                  </TabsTrigger>
                ))}
              </TabsList>

              <TabsContent value={activeTab}>
                <ScrollArea className="h-[500px]">
                  <div className="space-y-3 p-2">
                    {filteredDocuments.map((doc) => (
                      <Card key={doc.id} className="hover:shadow-md transition-shadow">
                        <CardContent className="pt-4 pb-4">
                          <div className="flex items-center gap-4">
                            <div className="flex-shrink-0 w-12 h-12 rounded-lg bg-muted flex items-center justify-center">
                              {getFileIcon(doc.type)}
                            </div>
                            <div className="flex-1 min-w-0">
                              <h4 className="font-medium truncate">{doc.name}</h4>
                              <div className="flex items-center gap-4 mt-1 text-xs text-muted-foreground">
                                <span>{doc.size}</span>
                                <span>{doc.pages} pages</span>
                                <span>{new Date(doc.uploadedAt).toLocaleDateString()}</span>
                              </div>
                            </div>
                            <div className="flex items-center gap-2">
                              {getStatusBadge(doc.status)}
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
                    {filteredDocuments.length === 0 && (
                      <div className="text-center py-12 text-muted-foreground">
                        No documents found
                      </div>
                    )}
                  </div>
                </ScrollArea>
              </TabsContent>
            </Tabs>
          </div>
        </CardContent>
      </Card>

      {isUploading && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
          <Card className="w-full max-w-md mx-4">
            <CardHeader>
              <CardTitle>Upload Document</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <input type="file" accept=".pdf,.docx,.txt,.md,.xlsx,.png,.jpg" className="w-full" />
              <div className="flex justify-end gap-2">
                <Button variant="outline" onClick={() => setIsUploading(false)}>Cancel</Button>
                <Button onClick={() => setIsUploading(false)}>Upload</Button>
              </div>
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  )
}