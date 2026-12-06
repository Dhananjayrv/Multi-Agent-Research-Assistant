import { useState } from 'react'
import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/textarea'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Label } from '@/components/ui/label'
import { Separator } from '@/components/ui/separator'
import { Search, FilePlus, Settings, Sparkles } from 'lucide-react'
import { cn } from '@/lib/utils'

export function ResearchWorkspace() {
  const [query, setQuery] = useState('')
  const [isLoading, setIsLoading] = useState(false)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!query.trim()) return
    setIsLoading(true)
    console.log('Starting research:', query)
    setIsLoading(false)
  }

  return (
    <div className="flex flex-col h-full max-w-4xl mx-auto w-full p-4 md:p-6 space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Multi-Agent Research Assistant</h1>
          <p className="text-muted-foreground mt-1">
            Start a new research project with our 7 specialized agents
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" size="sm">
            <Settings className="h-4 w-4 mr-2" />
            Settings
          </Button>
          <Button variant="outline" size="sm">
            <FilePlus className="h-4 w-4 mr-2" />
            Upload Document
          </Button>
        </div>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Sparkles className="h-5 w-5" />
            New Research Project
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="space-y-2">
              <Label htmlFor="research-query">Research Question</Label>
              <Textarea
                id="research-query"
                placeholder="What would you like to research? Be as specific as possible..."
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                rows={4}
                className="resize-none"
              />
            </div>

            <div className="grid gap-4 md:grid-cols-2">
              <div className="space-y-2">
                <Label htmlFor="research-depth">Research Depth</Label>
                <select
                  id="research-depth"
                  className={cn(
                    'flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm',
                    'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring'
                  )}
                >
                  <option value="quick">Quick (2-3 minutes)</option>
                  <option value="standard" selected>Standard (5-10 minutes)</option>
                  <option value="deep">Deep (15-30 minutes)</option>
                </select>
              </div>
              <div className="space-y-2">
                <Label htmlFor="output-format">Output Format</Label>
                <select
                  id="output-format"
                  className={cn(
                    'flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm',
                    'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring'
                  )}
                >
                  <option value="report">Full Report</option>
                  <option value="summary">Executive Summary</option>
                  <option value="bullets">Bullet Points</option>
                </select>
              </div>
            </div>

            <Button type="submit" size="lg" className="w-full" disabled={isLoading || !query.trim()}>
              {isLoading ? (
                <>
                  <svg className="mr-2 h-4 w-4 animate-spin" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                  </svg>
                  Starting Research...
                </>
              ) : (
                <>
                  <Search className="mr-2 h-4 w-4" />
                  Start Research
                </>
              )}
            </Button>
          </form>
        </CardContent>
      </Card>

      <div className="grid gap-4 md:grid-cols-3">
        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center gap-3">
              <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-primary/10">
                <Search className="h-6 w-6 text-primary" />
              </div>
              <div>
                <h3 className="font-semibold">Web Research</h3>
                <p className="text-sm text-muted-foreground">Real-time web search and analysis</p>
              </div>
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center gap-3">
              <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-primary/10">
                <FilePlus className="h-6 w-6 text-primary" />
              </div>
              <div>
                <h3 className="font-semibold">Document Analysis</h3>
                <p className="text-sm text-muted-foreground">Upload and analyze your documents</p>
              </div>
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center gap-3">
              <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-primary/10">
                <Sparkles className="h-6 w-6 text-primary" />
              </div>
              <div>
                <h3 className="font-semibold">Evidence-Backed Reports</h3>
                <p className="text-sm text-muted-foreground">Citations and conflict detection</p>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      <Separator />
      <div className="text-center text-sm text-muted-foreground">
        Powered by 7 specialized research agents: Planner, Web Researcher, Document Researcher,
        Technical Specialist, Academic Specialist, Critic, Reflector, Fact Checker, Writer
      </div>
    </div>
  )
}