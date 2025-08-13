import React, { useState, useEffect } from 'react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import PDFViewer from './components/PDFViewer';
import Sidebar from './components/Sidebar';
import Header from './components/Header';
import UploadModal from './components/UploadModal';
import { Document } from './types';
import { apiService } from './services/api';
import './App.css';

// Create a client
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
});

function App() {
  const [documents, setDocuments] = useState<Document[]>([]);
  const [currentDocument, setCurrentDocument] = useState<Document | null>(null);
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [uploadModalOpen, setUploadModalOpen] = useState(false);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Load documents on app start
  useEffect(() => {
    loadDocuments();
  }, []);

  const loadDocuments = async () => {
    try {
      setIsLoading(true);
      setError(null);
      const docs = await apiService.getDocuments();
      setDocuments(docs);
      
      // Select first document if none selected
      if (!currentDocument && docs.length > 0) {
        setCurrentDocument(docs[0]);
      }
    } catch (err) {
      console.error('Failed to load documents:', err);
      setError('Failed to load documents');
    } finally {
      setIsLoading(false);
    }
  };

  const handleDocumentUpload = async (file: File) => {
    try {
      const newDocument = await apiService.uploadDocument(file, (progress) => {
        console.log('Upload progress:', progress);
      });
      
      setDocuments(prev => [newDocument, ...prev]);
      setCurrentDocument(newDocument);
      setUploadModalOpen(false);
    } catch (err) {
      console.error('Failed to upload document:', err);
      throw err;
    }
  };

  const handleDocumentSelect = (document: Document) => {
    setCurrentDocument(document);
  };

  const handleSectionSelect = (sectionId: string, pageNumber?: number) => {
    console.log('Section selected:', sectionId, pageNumber);
    // This will trigger related sections loading in the sidebar
  };

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-500 mx-auto mb-4"></div>
          <div className="text-gray-600">Loading application...</div>
        </div>
      </div>
    );
  }

  if (error && documents.length === 0) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <div className="text-center">
          <div className="text-red-500 text-lg font-medium mb-2">Application Error</div>
          <div className="text-gray-600 text-sm mb-4">{error}</div>
          <button
            onClick={loadDocuments}
            className="px-4 py-2 bg-blue-500 text-white rounded hover:bg-blue-600"
          >
            Retry
          </button>
        </div>
      </div>
    );
  }

  return (
    <QueryClientProvider client={queryClient}>
      <div className="min-h-screen bg-gray-50 flex flex-col">
        {/* Header */}
        <Header
          onUploadClick={() => setUploadModalOpen(true)}
          onSidebarToggle={() => setSidebarOpen(!sidebarOpen)}
          currentDocument={currentDocument}
        />

        {/* Main Content */}
        <div className="flex-1 flex overflow-hidden">
          {/* Sidebar */}
          <Sidebar
            isOpen={sidebarOpen}
            documents={documents}
            currentDocument={currentDocument}
            onDocumentSelect={handleDocumentSelect}
            onSectionSelect={handleSectionSelect}
          />

          {/* PDF Viewer */}
          <main className="flex-1 overflow-hidden">
            {currentDocument ? (
              <PDFViewer
                document={currentDocument}
                onSectionSelect={handleSectionSelect}
                className="h-full"
              />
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
          onUpload={handleDocumentUpload}
        />
      </div>
    </QueryClientProvider>
  );
}

export default App;
