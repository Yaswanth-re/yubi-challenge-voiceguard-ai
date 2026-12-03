import { LogOut, User as UserIcon } from 'lucide-react';
import { useAuth } from '../../hooks/useAuth';

export function TopNav() {
  const { user, logout } = useAuth();

  return (
    <header className="h-14 bg-gray-800 border-b border-gray-700 flex items-center justify-between px-6 shrink-0">
      <div className="text-sm text-gray-400">
        AI Voice Agent Safety Platform
      </div>
      <div className="flex items-center gap-4">
        <div className="flex items-center gap-2 text-sm">
          <UserIcon className="h-4 w-4 text-gray-500" />
          <span className="text-gray-300">{user?.full_name}</span>
          <span className="text-xs bg-gray-700 px-2 py-0.5 rounded text-gray-400">{user?.role}</span>
        </div>
        <button onClick={logout} className="p-1.5 hover:bg-gray-700 rounded text-gray-400 hover:text-gray-200" title="Logout">
          <LogOut className="h-4 w-4" />
        </button>
      </div>
    </header>
  );
}
