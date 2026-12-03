import { useState } from 'react';
import { useLocation, Link } from 'react-router-dom';
import {
  LayoutDashboard, Activity, MessageSquare, AlertTriangle,
  Shield, Swords, GitCompare, Rocket, BookOpen, BarChart3,
  FileText, Settings, ChevronLeft, ChevronRight, ShieldCheck,
} from 'lucide-react';

const navItems = [
  { path: '/', label: 'Dashboard', icon: LayoutDashboard },
  { path: '/monitoring', label: 'Live Monitoring', icon: Activity },
  { path: '/conversations', label: 'Conversations', icon: MessageSquare },
  { path: '/incidents', label: 'Incidents', icon: AlertTriangle },
  { path: '/evaluations', label: 'Evaluations', icon: Shield },
  { path: '/adversarial', label: 'Adversarial Lab', icon: Swords },
  { path: '/regression', label: 'Regression Lab', icon: GitCompare },
  { path: '/deployment', label: 'Deployment Gate', icon: Rocket },
  { path: '/policies', label: 'Policies', icon: BookOpen },
  { path: '/analytics', label: 'Analytics', icon: BarChart3 },
  { path: '/audit', label: 'Audit Reports', icon: FileText },
  { path: '/settings', label: 'Settings', icon: Settings },
];

export function Sidebar() {
  const [collapsed, setCollapsed] = useState(false);
  const location = useLocation();

  return (
    <aside className={`${collapsed ? 'w-16' : 'w-60'} bg-gray-800 border-r border-gray-700 flex flex-col transition-all duration-200 shrink-0`}>
      <div className="flex items-center gap-2 p-4 border-b border-gray-700">
        <ShieldCheck className="h-7 w-7 text-blue-500 shrink-0" />
        {!collapsed && <span className="text-lg font-bold tracking-tight">VoiceGuard</span>}
      </div>
      <nav className="flex-1 py-2 overflow-y-auto">
        {navItems.map(({ path, label, icon: Icon }) => {
          const isActive = path === '/' ? location.pathname === '/' : location.pathname.startsWith(path);
          return (
            <Link
              key={path}
              to={path}
              className={`flex items-center gap-3 mx-2 px-3 py-2 rounded-lg text-sm transition-colors ${
                isActive ? 'bg-blue-600/20 text-blue-400' : 'text-gray-400 hover:bg-gray-700/50 hover:text-gray-200'
              }`}
              title={collapsed ? label : undefined}
            >
              <Icon className="h-4 w-4 shrink-0" />
              {!collapsed && <span>{label}</span>}
            </Link>
          );
        })}
      </nav>
      <button
        onClick={() => setCollapsed(!collapsed)}
        className="p-3 border-t border-gray-700 text-gray-500 hover:text-gray-300 flex items-center justify-center"
      >
        {collapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
      </button>
    </aside>
  );
}
