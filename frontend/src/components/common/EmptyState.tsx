import { Inbox } from 'lucide-react';

export function EmptyState({ title, description, action }: { title: string; description?: string; action?: { label: string; onClick: () => void } }) {
  return (
    <div className="flex flex-col items-center justify-center p-12 text-center">
      <Inbox className="h-16 w-16 text-gray-600 mb-4" />
      <h3 className="text-lg font-medium text-gray-300 mb-2">{title}</h3>
      {description && <p className="text-gray-500 mb-4 max-w-md">{description}</p>}
      {action && (
        <button onClick={action.onClick} className="px-4 py-2 bg-blue-600 hover:bg-blue-700 rounded text-sm">
          {action.label}
        </button>
      )}
    </div>
  );
}
