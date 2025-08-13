import React, { useState } from 'react';
import { Document } from '../types';

interface SidebarProps {
  isOpen: boolean;
  documents: Document[];
  currentDocument?: Document | null;
  onDocumentSelect: (document: Document) => void;
  onSectionSelect: (sectionId: string, pageNumber?: number) => void;
}

type ActivePanel = 'documents' | 'related' | 'insights' | 'podcast' | 'mindmap' | 'history';

const Sidebar: React.FC<SidebarProps> = ({
  isOpen,
  documents,
  currentDocument,
  onDocumentSelect,
  onSectionSelect,
}) => {
  const [activePanel, setActivePanel] = useState<ActivePanel>('documents');

  if (!isOpen) return null;

  const panels = [
    { id: 'documents', label: 'Documents', icon: '📄' },
    { id: 'related', label: 'Related', icon: '🔗' },
    { id: 'insights', label: 'Insights', icon: '💡' },
    { id: 'podcast', label: 'Podcast', icon: '🎧' },
    { id: 'mindmap', label: 'Mind Map', icon: '🧠' },
    { id: 'history', label: 'History', icon: '📚' },
  ] as const;

  const formatFileSize = (bytes: number): string => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  const formatDate = (dateString: string): string => {
    return new Date(dateString).toLocaleDateString('en-US', {
      month: 'short',
      day: 'numeric',
      year: 'numeric',
    });
  };

  return (
    <aside className="w-80 bg-white border-r border-gray-200 flex flex-col">
      {/* Panel Tabs */}
      <div className="border-b border-gray-200">
        <nav className="flex overflow-x-auto">
          {panels.map((panel) => (
            <button
              key={panel.id}
              onClick={() => setActivePanel(panel.id)}
              className={`flex-shrink-0 px-3 py-2 text-sm font-medium border-b-2 transition-colors ${
                activePanel === panel.id
                  ? 'border-blue-500 text-blue-600'
                  : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
              }`}
            >
              <span className="mr-1">{panel.icon}</span>
              {panel.label}
            </button>
          ))}
        </nav>
      </div>

      {/* Panel Content */}
      <div className="flex-1 overflow-y-auto">
        {activePanel === 'documents' && (
          <div className="p-4">
            <h3 className="text-sm font-medium text-gray-900 mb-3">
              Documents ({documents.length})
            </h3>
            <div className="space-y-2">
              {documents.map((doc) => (
                <div
                  key={doc.id}
                  onClick={() => onDocumentSelect(doc)}
                  className={`p-3 rounded-lg border cursor-pointer transition-colors ${
                    currentDocument?.id === doc.id
                      ? 'border-blue-200 bg-blue-50'
                      : 'border-gray-200 hover:border-gray-300 hover:bg-gray-50'
                  }`}
                >
                  <div className="flex items-start space-x-3">
                    <div className="flex-shrink-0 w-8 h-8 bg-red-100 rounded flex items-center justify-center">
                      <span className="text-red-600 text-xs font-medium">PDF</span>
                    </div>
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-medium text-gray-900 truncate">
                        {doc.originalFilename}
                      </p>
                      <div className="flex items-center space-x-2 mt-1">
                        <span className="text-xs text-gray-500">
                          {formatFileSize(doc.fileSize)}
                        </span>
                        <span className="text-xs text-gray-400">•</span>
                        <span className="text-xs text-gray-500">
                          {formatDate(doc.uploadDate)}
                        </span>
                      </div>
                      {doc.processed ? (
                        <div className="flex items-center mt-1">
                          <div className="w-2 h-2 bg-green-400 rounded-full mr-1"></div>
                          <span className="text-xs text-green-600">Processed</span>
                        </div>
                      ) : (
                        <div className="flex items-center mt-1">
                          <div className="w-2 h-2 bg-yellow-400 rounded-full mr-1 animate-pulse"></div>
                          <span className="text-xs text-yellow-600">Processing...</span>
                        </div>
                      )}
                    </div>
                  </div>
                </div>
              ))}
              {documents.length === 0 && (
                <div className="text-center py-8">
                  <div className="text-gray-400 text-4xl mb-2">📄</div>
                  <p className="text-sm text-gray-500">No documents uploaded yet</p>
                </div>
              )}
            </div>
          </div>
        )}

        {activePanel === 'related' && (
          <div className="p-4">
            <h3 className="text-sm font-medium text-gray-900 mb-3">Related Sections</h3>
            <div className="text-center py-8">
              <div className="text-gray-400 text-4xl mb-2">🔗</div>
              <p className="text-sm text-gray-500">
                Select a section in the PDF to see related content
              </p>
            </div>
          </div>
        )}

        {activePanel === 'insights' && (
          <div className="p-4">
            <h3 className="text-sm font-medium text-gray-900 mb-3">AI Insights</h3>
            <div className="text-center py-8">
              <div className="text-gray-400 text-4xl mb-2">💡</div>
              <p className="text-sm text-gray-500">
                AI-powered insights will appear here
              </p>
            </div>
          </div>
        )}

        {activePanel === 'podcast' && (
          <div className="p-4">
            <h3 className="text-sm font-medium text-gray-900 mb-3">Podcast Mode</h3>
            <div className="text-center py-8">
              <div className="text-gray-400 text-4xl mb-2">🎧</div>
              <p className="text-sm text-gray-500">
                Generate audio narration of your document
              </p>
              <button className="mt-4 px-4 py-2 bg-blue-500 text-white rounded-lg hover:bg-blue-600 transition-colors">
                Generate Podcast
              </button>
            </div>
          </div>
        )}

        {activePanel === 'mindmap' && (
          <div className="p-4">
            <h3 className="text-sm font-medium text-gray-900 mb-3">Mind Map</h3>
            <div className="text-center py-8">
              <div className="text-gray-400 text-4xl mb-2">🧠</div>
              <p className="text-sm text-gray-500">
                Visual concept map of your document
              </p>
            </div>
          </div>
        )}

        {activePanel === 'history' && (
          <div className="p-4">
            <h3 className="text-sm font-medium text-gray-900 mb-3">Query History</h3>
            <div className="text-center py-8">
              <div className="text-gray-400 text-4xl mb-2">📚</div>
              <p className="text-sm text-gray-500">
                Your previous queries and interactions
              </p>
            </div>
          </div>
        )}
      </div>
    </aside>
  );
};

export default Sidebar;
