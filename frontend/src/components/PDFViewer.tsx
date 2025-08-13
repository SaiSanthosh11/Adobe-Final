import React, { useEffect, useRef, useState } from 'react';
import { Document } from '../types';

interface PDFViewerProps {
  document: Document;
  onSectionSelect?: (sectionId: string, pageNumber?: number) => void;
  highlightSections?: Array<{
    sectionId: string;
    pageNumber: number;
    bbox?: { x: number; y: number; width: number; height: number };
  }>;
  className?: string;
}

interface AdobeViewerInstance {
  getAPIs: () => Promise<{
    getAnnotationManager: () => any;
    getPDFViewer: () => any;
  }>;
}

export const PDFViewer: React.FC<PDFViewerProps> = ({
  document,
  onSectionSelect,
  highlightSections = [],
  className = '',
}) => {
  const viewerRef = useRef<HTMLDivElement>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [viewerInstance, setViewerInstance] = useState<AdobeViewerInstance | null>(null);

  useEffect(() => {
    if (!document || !viewerRef.current) return;

    const initializeViewer = async () => {
      try {
        setIsLoading(true);
        setError(null);

        // Check if Adobe DC View is available
        if (!window.AdobeDC) {
          throw new Error('Adobe PDF Embed API not loaded');
        }

        const clientId = process.env.REACT_APP_ADOBE_CLIENT_ID;
        if (!clientId) {
          throw new Error('Adobe Client ID not configured');
        }

        // Clear previous viewer
        if (viewerRef.current) {
          viewerRef.current.innerHTML = '';
        }

        // Create new viewer instance
        const adobeDCView = new window.AdobeDC.View({
          clientId: clientId,
          divId: viewerRef.current!.id,
        });

        // Configure viewer
        const viewerConfig = {
          embedMode: 'SIZED_CONTAINER',
          showAnnotationTools: true,
          showLeftHandPanel: false,
          showDownloadPDF: false,
          showPrintPDF: false,
          showZoomControl: true,
          enableFormFilling: false,
          enableSearchAPIs: true,
          enableLinearization: true,
        };

        // Load PDF
        const filePromise = adobeDCView.previewFile(
          {
            content: {
              location: {
                url: `${process.env.REACT_APP_API_URL}/api/documents/${document.id}/download`,
              },
            },
            metaData: {
              fileName: document.originalFilename,
              id: document.id,
            },
          },
          viewerConfig
        );

        // Wait for viewer to load
        const viewer = await filePromise;
        setViewerInstance(viewer);

        // Set up event listeners
        viewer.getAPIs().then((apis: any) => {
          // Listen for page changes
          apis.getPDFViewer().getEventBus().on('pageChanged', (event: any) => {
            console.log('Page changed:', event.pageNumber);
          });

          // Listen for text selection
          apis.getPDFViewer().getEventBus().on('textSelected', (event: any) => {
            console.log('Text selected:', event);
            if (onSectionSelect) {
              // Try to determine section from selection
              onSectionSelect('selected_text', event.pageNumber);
            }
          });

          // Listen for annotation events
          apis.getAnnotationManager().addEventListener('annotationAdded', (event: any) => {
            console.log('Annotation added:', event);
          });
        });

        setIsLoading(false);
      } catch (err) {
        console.error('Failed to initialize PDF viewer:', err);
        setError(err instanceof Error ? err.message : 'Failed to load PDF viewer');
        setIsLoading(false);
      }
    };

    initializeViewer();

    // Cleanup
    return () => {
      if (viewerRef.current) {
        viewerRef.current.innerHTML = '';
      }
    };
  }, [document]);

  // Handle highlighting sections
  useEffect(() => {
    if (!viewerInstance || highlightSections.length === 0) return;

    const addHighlights = async () => {
      try {
        const apis = await viewerInstance.getAPIs();
        const annotationManager = apis.getAnnotationManager();

        // Clear existing highlights
        // Note: This is a simplified implementation
        // In a real app, you'd want to manage highlights more carefully

        // Add new highlights
        for (const section of highlightSections) {
          if (section.bbox) {
            const annotation = {
              type: 'highlight',
              page: section.pageNumber - 1, // Adobe uses 0-based page numbers
              rect: [
                section.bbox.x,
                section.bbox.y,
                section.bbox.x + section.bbox.width,
                section.bbox.y + section.bbox.height,
              ],
              color: '#FFD700', // Gold color for highlights
              opacity: 0.3,
              id: `highlight_${section.sectionId}`,
            };

            await annotationManager.addAnnotation(annotation);
          }
        }
      } catch (err) {
        console.error('Failed to add highlights:', err);
      }
    };

    addHighlights();
  }, [viewerInstance, highlightSections]);

  // Generate unique ID for the viewer div
  const viewerId = `adobe-pdf-viewer-${document.id}`;

  if (error) {
    return (
      <div className={`flex items-center justify-center h-full bg-gray-50 ${className}`}>
        <div className="text-center">
          <div className="text-red-500 text-lg font-medium mb-2">Failed to load PDF</div>
          <div className="text-gray-600 text-sm">{error}</div>
          <button
            onClick={() => window.location.reload()}
            className="mt-4 px-4 py-2 bg-blue-500 text-white rounded hover:bg-blue-600"
          >
            Retry
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className={`relative h-full ${className}`}>
      {isLoading && (
        <div className="absolute inset-0 flex items-center justify-center bg-white bg-opacity-90 z-10">
          <div className="text-center">
            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-500 mx-auto mb-4"></div>
            <div className="text-gray-600">Loading PDF...</div>
          </div>
        </div>
      )}
      <div
        ref={viewerRef}
        id={viewerId}
        className="w-full h-full"
        style={{ minHeight: '600px' }}
      />
    </div>
  );
};

export default PDFViewer;
