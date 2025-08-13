// Core types for the PDF Insights Platform

export interface Document {
  id: string;
  filename: string;
  originalFilename: string;
  filePath: string;
  fileSize: number;
  mimeType: string;
  uploadDate: string;
  processed: boolean;
  processingError?: string;
  metadata: Record<string, any>;
  createdAt: string;
  updatedAt: string;
}

export interface DocumentSection {
  id: string;
  documentId: string;
  sectionNumber: number;
  title?: string;
  content: string;
  pageNumber?: number;
  fontSize?: number;
  fontWeight?: string;
  bbox?: BoundingBox;
  createdAt: string;
}

export interface BoundingBox {
  x: number;
  y: number;
  width: number;
  height: number;
}

export interface RelatedSection {
  section: DocumentSection;
  similarityScore: number;
  snippet: string;
  document: Document;
}

export interface RelatedSectionsResponse {
  relatedSections: RelatedSection[];
  totalFound: number;
  processingTime: number;
}

export interface Insight {
  id: string;
  sectionId: string;
  type: 'key_insight' | 'did_you_know' | 'contradiction' | 'inspiration';
  content: string;
  confidenceScore: number;
  createdAt: string;
}

export interface InsightsResponse {
  insights: Insight[];
  processingTime: number;
}

export interface PodcastContent {
  id: string;
  title: string;
  content: string;
  audioUrl?: string;
  duration?: number;
  createdAt: string;
}

export interface VoiceQuery {
  query: string;
  response: string;
  audioUrl?: string;
  processingTime: number;
}

export interface MindMapNode {
  id: string;
  label: string;
  type: 'concept' | 'section' | 'document';
  sectionId?: string;
  documentId?: string;
  x: number;
  y: number;
}

export interface MindMapEdge {
  id: string;
  source: string;
  target: string;
  weight: number;
  type: 'related' | 'contains' | 'references';
}

export interface MindMapData {
  nodes: MindMapNode[];
  edges: MindMapEdge[];
}

export interface QueryHistory {
  id: string;
  sessionId: string;
  queryText: string;
  queryType: string;
  documentId?: string;
  responseData: any;
  responseTime: number;
  createdAt: string;
}

export interface UploadProgress {
  filename: string;
  progress: number;
  status: 'uploading' | 'processing' | 'complete' | 'error';
  error?: string;
}

// Adobe PDF Embed API types
export interface AdobeViewConfig {
  clientId: string;
  divId: string;
  fileMeta: {
    fileName: string;
    id: string;
  };
  filePromise?: Promise<ArrayBuffer>;
  content?: {
    location: {
      url: string;
    };
  };
}

export interface AdobePDFView {
  previewFile: (config: AdobeViewConfig, viewerConfig?: any) => Promise<any>;
}

declare global {
  interface Window {
    AdobeDC: {
      View: new (config: { clientId: string; divId: string }) => AdobePDFView;
    };
  }
}

// UI State types
export interface UIState {
  sidebarOpen: boolean;
  activePanel: 'related' | 'insights' | 'podcast' | 'mindmap' | 'history';
  isLoading: boolean;
  error?: string;
}

export interface AppState {
  documents: Document[];
  currentDocument?: Document;
  relatedSections: RelatedSection[];
  insights: Insight[];
  queryHistory: QueryHistory[];
  ui: UIState;
}
