
import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { useDropzone } from 'react-dropzone';
import './App.css';

const API_BASE = process.env.REACT_APP_API_URL || 'http://localhost:8000';
const ADOBE_CLIENT_ID = 'c5a0510665e747e49b42cb9daa8b5902';

async function waitForAdobeReady(timeoutMs=8000){
  const t=Date.now();
  while(!(window.__ADOBE_READY__&&window.AdobeDC)){
    if(Date.now()-t>timeoutMs) throw new Error('Adobe SDK not ready');
    await new Promise(r=>setTimeout(r,50));
  }
}

async function renderAdobePDF(documentId, fileName) {
  try {
    await waitForAdobeReady();
    const viewerElem = document.getElementById('adobe-dc-view');
    if (!viewerElem) return;
    viewerElem.innerHTML = '';
    const adobeDCView = new window.AdobeDC.View({ clientId: ADOBE_CLIENT_ID, divId: 'adobe-dc-view' });
    await adobeDCView.previewFile(
      {
        content: { location: { url: `${API_BASE}/api/documents/${documentId}/view` } },
        metaData: { fileName }
      },
      {
        embedMode: 'SIZED_CONTAINER',
        showLeftHandPanel: true,
        showAnnotationTools: false,
        showDownloadPDF: false,
        showPrintPDF: false
      }
    );
  } catch (e) {
    // eslint-disable-next-line no-console
    console.error('Adobe viewer error:', e);
  }
}

function App() {
  const [documents, setDocuments] = useState([]);
  const [currentDocument, setCurrentDocument] = useState(null);
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [uploadModalOpen, setUploadModalOpen] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);
  const [activePanel, setActivePanel] = useState('documents');
  const [relatedSections, setRelatedSections] = useState([]);
  const [insights, setInsights] = useState([]);
  const [loadingFeatures, setLoadingFeatures] = useState(false);

  // Load documents on app start
  useEffect(() => {
    loadDocuments();
  }, []);


  // Render Adobe viewer when current document changes
  useEffect(() => {
    if (currentDocument) {
      renderAdobePDF(currentDocument.id, currentDocument.original_filename);
    }
  }, [currentDocument]);

  const loadDocuments = async () => {
    try {
      setIsLoading(true);
      const response = await axios.get(`${API_BASE}/api/documents`);
      setDocuments(response.data);
      if (!currentDocument && response.data.length > 0) {
        setCurrentDocument(response.data[0]);
      }
    } catch (err) {
      console.error('Failed to load documents:', err);
      setError('Failed to load documents. Make sure the backend is running.');
    } finally {
      setIsLoading(false);
    }
  };

  const handleDocumentUpload = async (files) => {
    if (files.length === 0) return;

    const file = files[0];
    if (file.type !== 'application/pdf') {
      setError('Please select a PDF file');
      return;
    }

    try {
      setIsLoading(true);
      const formData = new FormData();
      formData.append('file', file);

      const response = await axios.post(`${API_BASE}/api/upload`, formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      });

      setDocuments(prev => [response.data, ...prev]);
      setCurrentDocument(response.data);
      setUploadModalOpen(false);
      setError(null);
    } catch (err) {
      console.error('Failed to upload document:', err);
      setError('Failed to upload document. Make sure the backend is running.');
    } finally {
      setIsLoading(false);
    }
  };

  const loadRelatedSections = async (documentId) => {
    if (!documentId) return;

    try {
      setLoadingFeatures(true);
      const response = await axios.post(`${API_BASE}/api/related-sections`, {
        document_id: documentId,
        max_results: 5
      });
      setRelatedSections(response.data.related_sections || []);
    } catch (err) {
      console.error('Failed to load related sections:', err);
    } finally {
      setLoadingFeatures(false);
    }
  };

  const loadInsights = async (documentId) => {
    if (!documentId) return;

    try {
      setLoadingFeatures(true);
      const sectionsResponse = await axios.get(`${API_BASE}/api/documents/${documentId}/sections`);
      const sections = sectionsResponse.data;

      if (sections.length > 0) {
        const insightsResponse = await axios.post(`${API_BASE}/api/insights`, {
          document_id: documentId,
          section_id: sections[0].id,
          insight_types: ['key_insight', 'did_you_know']
        });
        setInsights(insightsResponse.data.insights || []);
      }
    } catch (err) {
      console.error('Failed to load insights:', err);
    } finally {
      setLoadingFeatures(false);
    }
  };

  const UploadModal = ({ isOpen, onClose }) => {
    const { getRootProps, getInputProps, isDragActive } = useDropzone({
      onDrop: handleDocumentUpload,
      accept: {
        'application/pdf': ['.pdf'],
      },
      multiple: false,
    });

    if (!isOpen) return null;

    return (
      <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
        <div className="bg-white rounded-lg p-6 w-full max-w-md mx-4">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold text-gray-900">Upload PDF</h2>
            <button
              onClick={onClose}
              className="text-gray-400 hover:text-gray-600"
            >
              ✕
            </button>
          </div>

          {error && (
            <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-md">
              <div className="text-red-700 text-sm">{error}</div>
            </div>
          )}

          <div
            {...getRootProps()}
            className={`border-2 border-dashed rounded-lg p-8 text-center cursor-pointer transition-colors ${
              isDragActive
                ? 'border-blue-400 bg-blue-50'
                : 'border-gray-300 hover:border-gray-400'
            }`}
          >
            <input {...getInputProps()} />
            <div className="text-gray-400 text-4xl mb-4">📄</div>
            {isDragActive ? (
              <p className="text-blue-600">Drop the PDF file here...</p>
            ) : (
              <div>
                <p className="text-gray-600 mb-2">
                  Drag & drop a PDF file here, or click to select
                </p>
                <p className="text-sm text-gray-500">
                  Maximum file size: 50MB
                </p>
              </div>
            )}
          </div>

          <div className="mt-6 flex justify-end space-x-3">
            <button
              onClick={onClose}
              className="px-4 py-2 text-gray-600 hover:text-gray-800"
            >
              Cancel
            </button>
          </div>
        </div>
      </div>
    );
  };

  const Sidebar = () => {
    const panels = [
      { id: 'documents', label: 'Documents', icon: '📄' },
      { id: 'related', label: 'Related', icon: '🔗' },
      { id: 'insights', label: 'Insights', icon: '💡' },
      { id: 'podcast', label: 'Podcast', icon: '🎧' },
      { id: 'mindmap', label: 'Mind Map', icon: '🧠' },
      { id: 'history', label: 'History', icon: '📚' },
    ];

    if (!sidebarOpen) return null;

    return (
      <aside className="w-80 bg-white border-r border-gray-200 flex flex-col">
        {/* Panel Tabs */}
        <div className="border-b border-gray-200">
          <nav className="flex overflow-x-auto">
            {panels.map((panel) => (
              <button
                key={panel.id}
                onClick={() => {
                  setActivePanel(panel.id);
                  if (panel.id === 'related' && currentDocument) {
                    loadRelatedSections(currentDocument.id);
                  } else if (panel.id === 'insights' && currentDocument) {
                    loadInsights(currentDocument.id);
                  }
                }}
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
        <div className="flex-1 overflow-y-auto p-4">
          {activePanel === 'documents' && (
            <div>
              <h3 className="text-sm font-medium text-gray-900 mb-3">
                Documents ({documents.length})
              </h3>
              <div className="space-y-2">
                {documents.map((doc) => (
                  <div
                    key={doc.id}
                    onClick={() => setCurrentDocument(doc)}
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
                          {doc.original_filename}
                        </p>
                        <div className="flex items-center space-x-2 mt-1">
                          <span className="text-xs text-gray-500">
                            {Math.round(doc.file_size / 1024)} KB
                          </span>
                          <span className="text-xs text-gray-400">•</span>
                          <span className="text-xs text-gray-500">
                            {new Date(doc.upload_date).toLocaleDateString()}
                          </span>
                        </div>
                        <div className="flex items-center mt-1">
                          <div className={`w-2 h-2 rounded-full mr-1 ${
                            doc.processed ? 'bg-green-400' : 'bg-yellow-400 animate-pulse'
                          }`}></div>
                          <span className={`text-xs ${
                            doc.processed ? 'text-green-600' : 'text-yellow-600'
                          }`}>
                            {doc.processed ? 'Processed' : 'Processing...'}
                          </span>
                        </div>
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
            <div>
              <h3 className="text-sm font-medium text-gray-900 mb-3">Related Sections</h3>
              {loadingFeatures ? (
                <div className="text-center py-8">
                  <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500 mx-auto mb-2"></div>
                  <p className="text-sm text-gray-500">Finding related content...</p>
                </div>
              ) : relatedSections.length > 0 ? (
                <div className="space-y-3">
                  {relatedSections.map((related, index) => (
                    <div key={index} className="p-3 bg-gray-50 rounded-lg border">
                      <div className="flex items-start justify-between mb-2">
                        <h4 className="text-sm font-medium text-gray-900">{related.section.title}</h4>
                        <span className="text-xs bg-blue-100 text-blue-800 px-2 py-1 rounded">
                          {Math.round(related.similarity_score * 100)}% match
                        </span>
                      </div>
                      <p className="text-xs text-gray-600 mb-2">{related.snippet}</p>
                      <p className="text-xs text-gray-500">From: {related.document.original_filename}</p>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="text-center py-8">
                  <div className="text-gray-400 text-4xl mb-2">🔗</div>
                  <p className="text-sm text-gray-500">
                    {currentDocument ? 'No related sections found' : 'Select a document to see related content'}
                  </p>
                </div>
              )}
            </div>
          )}

          {activePanel === 'insights' && (
            <div>
              <h3 className="text-sm font-medium text-gray-900 mb-3">AI Insights</h3>
              {loadingFeatures ? (
                <div className="text-center py-8">
                  <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500 mx-auto mb-2"></div>
                  <p className="text-sm text-gray-500">Generating insights...</p>
                </div>
              ) : insights.length > 0 ? (
                <div className="space-y-3">
                  {insights.map((insight, index) => (
                    <div key={index} className="p-3 bg-gradient-to-r from-blue-50 to-purple-50 rounded-lg border">
                      <div className="flex items-center mb-2">
                        <span className="text-lg mr-2">
                          {insight.type === 'key_insight' ? '💡' : '🤔'}
                        </span>
                        <h4 className="text-sm font-medium text-gray-900 capitalize">
                          {insight.type.replace('_', ' ')}
                        </h4>
                        <span className="ml-auto text-xs bg-green-100 text-green-800 px-2 py-1 rounded">
                          {Math.round(insight.confidence_score * 100)}% confidence
                        </span>
                      </div>
                      <p className="text-sm text-gray-700">{insight.content}</p>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="text-center py-8">
                  <div className="text-gray-400 text-4xl mb-2">💡</div>
                  <p className="text-sm text-gray-500">
                    {currentDocument ? 'No insights generated yet' : 'Select a document to generate insights'}
                  </p>
                </div>
              )}
            </div>
          )}

          {activePanel === 'podcast' && (
            <div className="text-center py-8">
              <div className="text-gray-400 text-4xl mb-2">🎧</div>
              <p className="text-sm text-gray-500 mb-4">Generate audio narration of your document</p>
              {currentDocument && (
                <button className="px-4 py-2 bg-blue-500 text-white rounded-lg hover:bg-blue-600 transition-colors">
                  Generate Podcast
                </button>
              )}
            </div>
          )}

          {activePanel === 'mindmap' && (
            <div className="text-center py-8">
              <div className="text-gray-400 text-4xl mb-2">🧠</div>
              <p className="text-sm text-gray-500">Visual concept map of your document</p>
            </div>
          )}

          {activePanel === 'history' && (
            <div className="text-center py-8">
              <div className="text-gray-400 text-4xl mb-2">📚</div>
              <p className="text-sm text-gray-500">Your previous queries and interactions</p>
            </div>
          )}
        </div>
      </aside>
    );
  };

  if (isLoading && documents.length === 0) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-500 mx-auto mb-4"></div>
          <div className="text-gray-600">Loading application...</div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50 flex flex-col">
      {/* Header */}
      <header className="bg-white border-b border-gray-200 px-4 py-3 flex items-center justify-between">
        <div className="flex items-center space-x-4">
          <button
            onClick={() => setSidebarOpen(!sidebarOpen)}
            className="p-2 rounded-md hover:bg-gray-100 transition-colors"
          >
            <svg className="w-5 h-5 text-gray-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 12h16M4 18h16" />
            </svg>
          </button>

          <div className="flex items-center space-x-3">
            <div className="w-8 h-8 bg-blue-500 rounded-lg flex items-center justify-center">
              <svg className="w-5 h-5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
              </svg>
            </div>
            <div>
              <h1 className="text-lg font-semibold text-gray-900">PDF Insights Platform</h1>
              {currentDocument && (
                <p className="text-sm text-gray-500 truncate max-w-xs">
                  {currentDocument.original_filename}
                </p>
              )}
            </div>
          </div>
        </div>

        <div className="flex items-center space-x-3">
          <button
            onClick={() => setUploadModalOpen(true)}
            className="px-4 py-2 bg-blue-500 text-white rounded-lg hover:bg-blue-600 transition-colors flex items-center space-x-2"
          >
            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
            </svg>
            <span>Upload PDF</span>
          </button>
        </div>
      </header>

      {/* Main Content */}
      <div className="flex-1 flex overflow-hidden">
        <Sidebar />

        {/* PDF Viewer */}
        <main className="flex-1 overflow-hidden">
          {currentDocument ? (
            <div className="h-full flex flex-col bg-white">
              <div className="border-b border-gray-200 px-4 py-2 bg-gray-50">
                <div className="flex items-center justify-between">
                  <div>
                    <h3 className="text-sm font-medium text-gray-900">{currentDocument.original_filename}</h3>
                    <p className="text-xs text-gray-500">
                      {Math.round(currentDocument.file_size / 1024)} KB • {currentDocument.metadata.page_count} pages
                    </p>
                  </div>
                  <div className="flex items-center space-x-2">
                    <span className="text-xs bg-green-100 text-green-800 px-2 py-1 rounded">
                      Adobe API Ready
                    </span>
                    <button
                      onClick={() => window.open(`${API_BASE}/api/documents/${currentDocument.id}/download`, '_blank')}
                      className="text-xs bg-blue-100 text-blue-800 px-2 py-1 rounded hover:bg-blue-200"
                    >
                      Download
                    </button>
                  </div>
                </div>
              </div>
              <div className="flex-1 relative">
                <div id="adobe-dc-view" className="w-full h-full" />
                <div className="absolute top-4 right-4 bg-white bg-opacity-90 p-2 rounded shadow">
                  <p className="text-xs text-gray-600">Client ID: {ADOBE_CLIENT_ID.substring(0, 8)}...</p>
                </div>
              </div>
            </div>
          ) : (
            <div className="h-full flex items-center justify-center">
              <div className="text-center">
                <div className="text-gray-400 text-6xl mb-4">📄</div>
                <h2 className="text-xl font-medium text-gray-600 mb-2">
                  No document selected
                </h2>
                <p className="text-gray-500 mb-6">
                  Upload a PDF to get started with AI-powered insights
                </p>
                <button
                  onClick={() => setUploadModalOpen(true)}
                  className="px-6 py-3 bg-blue-500 text-white rounded-lg hover:bg-blue-600 transition-colors"
                >
                  Upload PDF
                </button>
              </div>
            </div>
          )}
        </main>
      </div>

      {/* Upload Modal */}
      <UploadModal
        isOpen={uploadModalOpen}
        onClose={() => setUploadModalOpen(false)}
      />
    </div>
  );
}

export default App;









