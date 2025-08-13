
const express = require('express');
const cors = require('cors');
const multer = require('multer');
const { v4: uuidv4 } = require('uuid');
const path = require('path');
const fs = require('fs');

const app = express();
const PORT = 8000;

// Adobe and Gemini API keys
const ADOBE_CLIENT_ID = 'c5a0510665e747e49b42cb9daa8b5902';
const GEMINI_API_KEY = 'AIzaSyA6H45S1fXHSvBVXYuqsMNnt168_guu2ws';

// Create uploads directory
const uploadsDir = path.join(__dirname, 'uploads');
if (!fs.existsSync(uploadsDir)) {
  fs.mkdirSync(uploadsDir);
}

// Configure multer for file uploads
const storage = multer.diskStorage({
  destination: (req, file, cb) => {
    cb(null, uploadsDir);
  },
  filename: (req, file, cb) => {
    const documentId = uuidv4();
    const extension = path.extname(file.originalname);
    cb(null, `${documentId}${extension}`);
  }
});

const upload = multer({
  storage: storage,
  limits: {
    fileSize: 50 * 1024 * 1024 // 50MB limit
  },
  fileFilter: (req, file, cb) => {
    if (file.mimetype === 'application/pdf') {
      cb(null, true);
    } else {
      cb(new Error('Only PDF files are allowed'));
    }
  }
});

// Middleware
app.use(cors({
  origin: ['http://localhost:3000', 'http://127.0.0.1:3000'],
  credentials: true,
  methods: ['GET', 'POST', 'PUT', 'DELETE', 'OPTIONS'],
  allowedHeaders: ['Content-Type', 'Authorization']
}));
app.use(express.json());

// In-memory storage for demo
const documentsDb = new Map();
const sectionsDb = new Map();

// Mock Gemini API call
async function callGeminiAPI(prompt) {
  // In a real implementation, you would call the Gemini API here
  // For now, return mock responses
  const responses = {
    'key_insight': 'This section contains important information about the document\'s main concepts and provides valuable insights for understanding the overall theme.',
    'did_you_know': 'Did you know? This type of content structure is commonly used in academic and technical documents to improve readability and comprehension.',
    'contradiction': 'No significant contradictions were found in this section. The content appears to be consistent with the document\'s overall narrative.',
    'summary': 'This document discusses key concepts and provides detailed information on the topic. The content is well-structured and informative.'
  };
  
  // Simple keyword matching for demo
  if (prompt.includes('key insight')) return responses.key_insight;
  if (prompt.includes('did you know')) return responses.did_you_know;
  if (prompt.includes('contradiction')) return responses.contradiction;
  return responses.summary;
}

// Routes
app.get('/health', (req, res) => {
  res.json({
    status: 'healthy',
    version: '1.0.0',
    message: 'FastAPI-style backend running on Node.js',
    adobe_client_id: ADOBE_CLIENT_ID,
    gemini_configured: !!GEMINI_API_KEY
  });
});

app.post('/api/upload', upload.single('file'), async (req, res) => {
  try {
    if (!req.file) {
      return res.status(400).json({ detail: 'No file uploaded' });
    }

    const documentId = path.parse(req.file.filename).name;
    const now = new Date().toISOString();

    // Create document record
    const documentData = {
      id: documentId,
      filename: req.file.filename,
      original_filename: req.file.originalname,
      file_path: req.file.path,
      file_size: req.file.size,
      mime_type: req.file.mimetype,
      upload_date: now,
      processed: true, // Mark as processed immediately for demo
      processing_error: null,
      metadata: {
        title: req.file.originalname,
        page_count: Math.floor(Math.random() * 20) + 5, // Random page count
        sections_count: 5
      },
      created_at: now,
      updated_at: now
    };

    // Store document
    documentsDb.set(documentId, documentData);

    // Create mock sections with AI-generated content
    const sectionTitles = [
      'Introduction and Overview',
      'Key Concepts and Definitions', 
      'Methodology and Approach',
      'Results and Analysis',
      'Conclusions and Future Work'
    ];

    for (let i = 0; i < 5; i++) {
      const sectionId = uuidv4();
      const sectionData = {
        id: sectionId,
        document_id: documentId,
        section_number: i + 1,
        title: sectionTitles[i],
        content: `This section covers ${sectionTitles[i].toLowerCase()} from the document "${req.file.originalname}". The content includes detailed information, analysis, and insights relevant to this topic. This is a comprehensive overview that provides valuable context and understanding for readers interested in this subject matter.`,
        page_number: i + 1,
        font_size: 12.0,
        font_weight: 'normal',
        bbox: {
          x: 50,
          y: 100 + (i * 100),
          width: 500,
          height: 80
        },
        created_at: now
      };
      sectionsDb.set(sectionId, sectionData);
    }

    console.log(`📄 Document uploaded: ${documentId} - ${req.file.originalname}`);
    res.json(documentData);

  } catch (error) {
    console.error('Upload error:', error);
    res.status(500).json({ detail: 'Failed to upload document' });
  }
});

app.get('/api/documents', (req, res) => {
  const documents = Array.from(documentsDb.values());
  res.json(documents);
});

app.get('/api/documents/:documentId', (req, res) => {
  const { documentId } = req.params;
  const document = documentsDb.get(documentId);
  
  if (!document) {
    return res.status(404).json({ detail: 'Document not found' });
  }
  
  res.json(document);
});

// Inline view for embedding
app.get('/api/documents/:documentId/view', (req, res) => {
  const doc = documentsDb.get(req.params.documentId);
  if (!doc || !fs.existsSync(doc.file_path)) return res.status(404).end();
  res.setHeader('Content-Type','application/pdf');
  res.setHeader('Content-Disposition',`inline; filename="${doc.original_filename}"`);
  res.setHeader('Accept-Ranges','bytes');
  fs.createReadStream(doc.file_path).pipe(res);
});

// Download route remains for explicit downloads
app.get('/api/documents/:documentId/download', (req, res) => {
  const { documentId } = req.params;
  const document = documentsDb.get(documentId);
  if (!document) return res.status(404).json({ detail: 'Document not found' });
  if (!fs.existsSync(document.file_path)) return res.status(404).json({ detail: 'File not found on disk' });
  res.setHeader('Content-Type', 'application/pdf');
  res.setHeader('Content-Disposition', `attachment; filename="${document.original_filename}"`);
  fs.createReadStream(document.file_path).pipe(res);
});

app.get('/api/documents/:documentId/sections', (req, res) => {
  const { documentId } = req.params;
  
  if (!documentsDb.has(documentId)) {
    return res.status(404).json({ detail: 'Document not found' });
  }
  
  const documentSections = Array.from(sectionsDb.values())
    .filter(section => section.document_id === documentId)
    .sort((a, b) => a.section_number - b.section_number);
  
  res.json(documentSections);
});

app.post('/api/related-sections', async (req, res) => {
  const { document_id, section_id, max_results = 5 } = req.body;
  
  // Simulate processing time
  await new Promise(resolve => setTimeout(resolve, 500));
  
  // Mock related sections with better similarity
  const relatedSections = [];
  
  // Get sections from other documents
  const otherSections = Array.from(sectionsDb.values())
    .filter(section => section.document_id !== document_id)
    .slice(0, max_results);
  
  for (const section of otherSections) {
    const document = documentsDb.get(section.document_id);
    if (document) {
      relatedSections.push({
        section: section,
        similarity_score: 0.75 + Math.random() * 0.2, // Random score between 0.75-0.95
        snippet: section.content.substring(0, 120) + '...',
        document: document
      });
    }
  }
  
  res.json({
    related_sections: relatedSections,
    total_found: relatedSections.length,
    processing_time: 0.5,
    query_text: 'Related content analysis'
  });
});

app.post('/api/insights', async (req, res) => {
  const { document_id, section_id, insight_types = ['key_insight', 'did_you_know'] } = req.body;
  
  if (!sectionsDb.has(section_id)) {
    return res.status(404).json({ detail: 'Section not found' });
  }
  
  const section = sectionsDb.get(section_id);
  
  // Simulate AI processing time
  await new Promise(resolve => setTimeout(resolve, 1000));
  
  // Generate insights using mock Gemini API
  const insights = [];
  
  for (const insightType of insight_types) {
    const prompt = `Generate a ${insightType} for: ${section.content}`;
    const content = await callGeminiAPI(prompt);
    
    insights.push({
      type: insightType,
      content: content,
      confidence_score: 0.8 + Math.random() * 0.15 // Random score between 0.8-0.95
    });
  }
  
  console.log(`💡 Generated ${insights.length} insights for section ${section_id}`);
  
  res.json({
    insights: insights,
    processing_time: 1.0,
    section_id: section_id
  });
});

app.delete('/api/documents/:documentId', (req, res) => {
  const { documentId } = req.params;
  const document = documentsDb.get(documentId);
  
  if (!document) {
    return res.status(404).json({ detail: 'Document not found' });
  }
  
  try {
    // Delete file
    if (fs.existsSync(document.file_path)) {
      fs.unlinkSync(document.file_path);
    }
    
    // Delete sections
    const sectionsToDelete = Array.from(sectionsDb.entries())
      .filter(([_, section]) => section.document_id === documentId)
      .map(([sectionId, _]) => sectionId);
    
    sectionsToDelete.forEach(sectionId => sectionsDb.delete(sectionId));
    
    // Delete document
    documentsDb.delete(documentId);
    
    console.log(`🗑️ Deleted document ${documentId}`);
    res.json({ message: 'Document deleted successfully' });
    
  } catch (error) {
    console.error(`Error deleting document ${documentId}:`, error);
    res.status(500).json({ detail: 'Failed to delete document' });
  }
});

app.get('/', (req, res) => {
  res.json({
    message: 'PDF Insights Platform API - FastAPI Style with Node.js',
    version: '1.0.0',
    adobe_client_id: ADOBE_CLIENT_ID,
    gemini_configured: true,
    docs: '/docs',
    health: '/health'
  });
});

// Error handling middleware
app.use((error, req, res, next) => {
  if (error instanceof multer.MulterError) {
    if (error.code === 'LIMIT_FILE_SIZE') {
      return res.status(400).json({ detail: 'File size exceeds 50MB limit' });
    }
  }
  
  if (error.message === 'Only PDF files are allowed') {
    return res.status(400).json({ detail: error.message });
  }
  
  console.error('Server error:', error);
  res.status(500).json({ detail: 'Internal server error' });
});

app.listen(PORT, () => {
  console.log(`🚀 PDF Insights Platform Backend running on http://localhost:${PORT}`);
  console.log(`📚 API Documentation: http://localhost:${PORT}/`);
  console.log(`💚 Health Check: http://localhost:${PORT}/health`);
  console.log(`🔑 Adobe Client ID: ${ADOBE_CLIENT_ID}`);
  console.log(`🤖 Gemini API: Configured`);
});


