import React, { useState, useEffect } from 'react';

interface InsightsPanelProps {
  documentId: string;
}

const exportOptions = [
  { label: 'Markdown', endpoint: '/api/analytics/export/markdown', type: 'text/markdown', ext: 'md' },
  { label: 'JSON', endpoint: '/api/analytics/export/json', type: 'application/json', ext: 'json' },
  { label: 'CSV', endpoint: '/api/analytics/export/csv', type: 'text/csv', ext: 'csv' },
];

const vizTabs = [
  { label: 'Mind Map', key: 'mindmap' },
  { label: 'Timeline', key: 'timeline' },
  { label: 'Bubble Map', key: 'bubblemap' },
];

const InsightsPanel: React.FC<InsightsPanelProps> = ({ documentId }) => {
  const [activeTab, setActiveTab] = useState('mindmap');
  const [vizData, setVizData] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!documentId) return;
    fetchVizData(activeTab);
    // eslint-disable-next-line
  }, [documentId, activeTab]);

  const fetchVizData = async (tab: string) => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`/api/ai-features/visualization/${tab}/${documentId}`);
      if (!res.ok) throw new Error('Failed to load visualization');
      setVizData(await res.json());
    } catch (err) {
      setError('Failed to load visualization');
    } finally {
      setLoading(false);
    }
  };

  const handleExport = async (option: typeof exportOptions[0]) => {
    try {
      const res = await fetch(option.endpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ highlights: [], summary: '' }), // Replace with real data
      });
      if (!res.ok) throw new Error('Export failed');
      const blob = await res.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `export.${option.ext}`;
      a.click();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      alert('Export failed');
    }
  };

  return (
    <div className="bg-white shadow-lg rounded-lg p-4 w-full max-w-lg mx-auto mt-8">
      <div className="flex justify-between mb-4">
        <div className="font-bold text-lg">Insights & Export</div>
        <div className="space-x-2">
          {exportOptions.map(opt => (
            <button
              key={opt.label}
              onClick={() => handleExport(opt)}
              className="px-2 py-1 bg-blue-500 text-white rounded hover:bg-blue-600 text-sm"
            >
              Export {opt.label}
            </button>
          ))}
        </div>
      </div>
      <div className="mb-4">
        <div className="flex space-x-2 mb-2">
          {vizTabs.map(tab => (
            <button
              key={tab.key}
              onClick={() => setActiveTab(tab.key)}
              className={`px-3 py-1 rounded ${activeTab === tab.key ? 'bg-blue-500 text-white' : 'bg-gray-200 text-gray-700'}`}
            >
              {tab.label}
            </button>
          ))}
        </div>
        <div className="border rounded p-2 min-h-[120px] bg-gray-50">
          {loading && <div>Loading...</div>}
          {error && <div className="text-red-500">{error}</div>}
          {!loading && !error && vizData && (
            <pre className="text-xs overflow-x-auto">{JSON.stringify(vizData, null, 2)}</pre>
          )}
        </div>
      </div>
      <div className="mt-4">
        <div className="font-semibold mb-2">Session & Bookmarks</div>
        <div className="flex space-x-2">
          <button className="px-2 py-1 bg-green-500 text-white rounded hover:bg-green-600 text-sm">Save Session</button>
          <button className="px-2 py-1 bg-yellow-500 text-white rounded hover:bg-yellow-600 text-sm">Resume Session</button>
          <button className="px-2 py-1 bg-purple-500 text-white rounded hover:bg-purple-600 text-sm">Add Bookmark</button>
        </div>
      </div>
    </div>
  );
};

export default InsightsPanel;
