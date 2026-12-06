import { NavLink } from 'react-router-dom'
import { cn } from '@/lib/utils'
import {
  LayoutDashboard,
  History,
  FolderOpen,
  Settings,
  Search,
  FileText,
  ChevronLeft,
  ChevronRight,
} from 'lucide-react'
import { Button } from '@/components/ui/button'
import { ScrollArea } from '@/components/ui/scroll-area'

interface SidebarProps {
  collapsed?: boolean
}

const navigation = [
  { name: 'Research', href: '/', icon: Search },
  { name: 'Live View', href: '/research/new/live', icon: LayoutDashboard },
  { name: 'History', href: '/history', icon: History },
  { name: 'Documents', href: '/documents', icon: FolderOpen },
  { name: 'Settings', href: '/settings', icon: Settings },
]

export function Sidebar({ collapsed = false }: SidebarProps) {
  return (
    <aside
      className={cn(
        'fixed left-0 top-0 z-40 h-screen border-r bg-card transition-all duration-200',
        collapsed ? 'w-16' : 'w-64'
      )}
    >
      <div className="flex h-full flex-col">
        <div className="flex h-16 items-center justify-between border-b px-4">
          {!collapsed && (
            <span className="font-bold text-lg">MARA</span>
          )}
          <Button
            variant="ghost"
            size="icon"
            className={cn('h-8 w-8', collapsed && 'justify-center')}
            onClick={() => window.dispatchEvent(new CustomEvent('sidebar-toggle'))}
            aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          >
            {collapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
          </Button>
        </div>

        <ScrollArea className="flex-1 py-4">
          <nav className={cn('px-2 space-y-1', collapsed && 'justify-center')}>
            {navigation.map((item) => (
              <NavLink
                key={item.name}
                to={item.href}
                className={cn(
                  'flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors',
                  'hover:bg-accent hover:text-accent-foreground',
                  'data-[active]:bg-primary data-[active]:text-primary-foreground',
                  collapsed && 'justify-center px-2'
                )}
                title={collapsed ? item.name : undefined}
              >
                <item.icon className="h-5 w-5 flex-shrink-0" aria-hidden="true" />
                {!collapsed && <span>{item.name}</span>}
              </NavLink>
            ))}
          </nav>
        </ScrollArea>

        <div className="border-t p-4">
          {!collapsed && (
            <div className="space-y-2 text-xs text-muted-foreground">
              <p className="font-medium">Quick Actions</p>
              <div className="grid grid-cols-2 gap-2">
                <Button variant="outline" size="sm" className="h-8 text-xs">
                  <Search className="h-3 w-3 mr-1" />
                  New Research
                </Button>
                <Button variant="outline" size="sm" className="h-8 text-xs">
                  <FileText className="h-3 w-3 mr-1" />
                  Upload Doc
                </Button>
              </div>
            </div>
          )}
        </div>
      </div>
    </aside>
  )
}