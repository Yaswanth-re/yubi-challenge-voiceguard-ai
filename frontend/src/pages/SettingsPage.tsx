import { useQuery } from '@tanstack/react-query';
import { Settings, User as UserIcon, Shield, Server, Key } from 'lucide-react';
import { useAuth } from '../hooks/useAuth';
import { Card } from '../components/common/Card';
import api from '../services/api';

export function SettingsPage() {
  const { user } = useAuth();

  const { data: health } = useQuery({
    queryKey: ['health'],
    queryFn: async () => {
      const res = await api.get('/../../health');
      return res.data;
    },
    retry: false,
  });

  const { data: ready } = useQuery({
    queryKey: ['ready'],
    queryFn: async () => {
      const res = await api.get('/../../ready');
      return res.data;
    },
    retry: false,
  });

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Settings</h1>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card className="p-5">
          <div className="flex items-center gap-3 mb-4">
            <UserIcon className="h-5 w-5 text-blue-400" />
            <h3 className="text-sm font-medium">User Profile</h3>
          </div>
          {user && (
            <div className="space-y-3 text-sm">
              <div className="flex justify-between py-2 border-b border-gray-700">
                <span className="text-gray-400">Name</span>
                <span>{user.full_name}</span>
              </div>
              <div className="flex justify-between py-2 border-b border-gray-700">
                <span className="text-gray-400">Email</span>
                <span>{user.email}</span>
              </div>
              <div className="flex justify-between py-2 border-b border-gray-700">
                <span className="text-gray-400">Role</span>
                <span className="bg-blue-500/20 text-blue-400 px-2 py-0.5 rounded text-xs">{user.role}</span>
              </div>
              <div className="flex justify-between py-2 border-b border-gray-700">
                <span className="text-gray-400">Tenant ID</span>
                <span className="font-mono text-xs">{user.tenant_id}</span>
              </div>
              <div className="flex justify-between py-2">
                <span className="text-gray-400">Status</span>
                <span className={user.is_active ? 'text-green-400' : 'text-red-400'}>{user.is_active ? 'Active' : 'Inactive'}</span>
              </div>
            </div>
          )}
        </Card>

        <Card className="p-5">
          <div className="flex items-center gap-3 mb-4">
            <Shield className="h-5 w-5 text-purple-400" />
            <h3 className="text-sm font-medium">Roles & Permissions</h3>
          </div>
          <div className="space-y-2 text-sm">
            {[
              { role: 'ADMIN', perms: 'Full access to all features, user management, tenant configuration' },
              { role: 'SECURITY_ANALYST', perms: 'Manage evaluations, incidents, adversarial tests, deployment gates' },
              { role: 'AUDITOR', perms: 'Read access to all data, generate reports, view audit logs' },
              { role: 'VIEWER', perms: 'Read-only access to dashboards and conversation data' },
            ].map(({ role, perms }) => (
              <div key={role} className={`px-3 py-2 rounded ${user?.role === role ? 'bg-blue-500/10 border border-blue-800' : 'bg-gray-700/30'}`}>
                <div className="font-medium text-xs">{role} {user?.role === role && <span className="text-blue-400">(Your role)</span>}</div>
                <div className="text-xs text-gray-500">{perms}</div>
              </div>
            ))}
          </div>
        </Card>

        <Card className="p-5">
          <div className="flex items-center gap-3 mb-4">
            <Key className="h-5 w-5 text-yellow-400" />
            <h3 className="text-sm font-medium">API Configuration</h3>
          </div>
          <div className="space-y-3 text-sm">
            <div className="flex justify-between py-2 border-b border-gray-700">
              <span className="text-gray-400">API Base URL</span>
              <span className="font-mono text-xs">{import.meta.env.VITE_API_URL || '/api/v1'}</span>
            </div>
            <div className="flex justify-between py-2 border-b border-gray-700">
              <span className="text-gray-400">Authentication</span>
              <span className="text-green-400">JWT Bearer Token</span>
            </div>
            <div className="flex justify-between py-2">
              <span className="text-gray-400">API Docs</span>
              <a href="/api/v1/docs" target="_blank" rel="noopener noreferrer" className="text-blue-400 hover:underline">/api/v1/docs</a>
            </div>
          </div>
        </Card>

        <Card className="p-5">
          <div className="flex items-center gap-3 mb-4">
            <Server className="h-5 w-5 text-green-400" />
            <h3 className="text-sm font-medium">Environment Status</h3>
          </div>
          <div className="space-y-3 text-sm">
            <div className="flex justify-between py-2 border-b border-gray-700">
              <span className="text-gray-400">API Server</span>
              <span className={health ? 'text-green-400' : 'text-red-400'}>{health ? 'Healthy' : 'Unreachable'}</span>
            </div>
            <div className="flex justify-between py-2 border-b border-gray-700">
              <span className="text-gray-400">Database</span>
              <span className={ready?.database ? 'text-green-400' : 'text-yellow-400'}>{ready?.database ? 'Connected' : 'Unknown'}</span>
            </div>
            <div className="flex justify-between py-2 border-b border-gray-700">
              <span className="text-gray-400">Redis</span>
              <span className={ready?.redis ? 'text-green-400' : 'text-yellow-400'}>{ready?.redis ? 'Connected' : 'Unknown'}</span>
            </div>
            <div className="flex justify-between py-2 border-b border-gray-700">
              <span className="text-gray-400">Kafka</span>
              <span className={ready?.kafka ? 'text-green-400' : 'text-yellow-400'}>{ready?.kafka ? 'Connected' : 'Unknown'}</span>
            </div>
            <div className="flex justify-between py-2">
              <span className="text-gray-400">LLM Provider</span>
              <span className={ready?.llm_provider ? 'text-green-400' : 'text-gray-500'}>{ready?.llm_provider || 'Not configured'}</span>
            </div>
          </div>
        </Card>
      </div>
    </div>
  );
}
