const express = require('express');
const cors = require('cors');
const multer = require('multer');
const { v4: uuidv4 } = require('uuid');
const path = require('path');
const fs = require('fs');

const app = express();
const PORT = 8000;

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
  origin: 'http://localhost:3000',
  credentials: true
}));
app.use(express.json());

// In-memory storage for demo
const documentsDb = new Map();
const sectionsDb = new Map();

// Routes
app.get('/health', (req, res) => {
  res.json({
    status: 'healthy',
    version: '1.0.0',
    message: 'Node.js backend running'
  });
});

app.post('/api/upload', upload.single('file'), (req, res) => {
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
        page_count: 10, // Mock data
        sections_count: 5
      },
      created_at: now,
      updated_at: now
    };

    // Store document
    documentsDb.set(documentId, documentData);

    // Create mock sections
    for (let i = 0; i < 5; i++) {
      const sectionId = uuidv4();
      const sectionData = {
        id: sectionId,
        document_id: documentId,
        section_number: i + 1,
        title: `Section ${i + 1}`,
        content: `This is the content of section ${i + 1} from ${req.file.originalname}. `.repeat(10),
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

    console.log(`Document uploaded: ${documentId}`);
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

app.post('/api/related-sections', (req, res) => {
  const { document_id, section_id, max_results = 5 } = req.body;
  
  // Mock related sections
  const relatedSections = [];
  
  // Get some random sections from other documents
  const otherSections = Array.from(sectionsDb.values())
    .filter(section => section.document_id !== document_id)
    .slice(0, max_results);
  
  for (const section of otherSections) {
    const document = documentsDb.get(section.document_id);
    if (document) {
      relatedSections.push({
        section: section,
        similarity_score: 0.85, // Mock score
        snippet: section.content.substring(0, 150) + '...',
        document: document
      });
    }
  }
  
  res.json({
    related_sections: relatedSections,
    total_found: relatedSections.length,
    processing_time: 0.5,
    query_text: 'Mock query'
  });
});

app.post('/api/insights', (req, res) => {
  const { section_id } = req.body;
  
  if (!sectionsDb.has(section_id)) {
    return res.status(404).json({ detail: 'Section not found' });
  }
  
  // Mock insights
  const insights = [
    {
      type: 'key_insight',
      content: 'This section discusses important concepts related to the document\'s main theme.',
      confidence_score: 0.9
    },
    {
      type: 'did_you_know',
      content: 'Did you know? This type of content is commonly found in technical documentation.',
      confidence_score: 0.8
    }
  ];
  
  res.json({
    insights: insights,
    processing_time: 1.2,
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
    
    console.log(`Deleted document ${documentId}`);
    res.json({ message: 'Document deleted successfully' });
    
  } catch (error) {
    console.error(`Error deleting document ${documentId}:`, error);
    res.status(500).json({ detail: 'Failed to delete document' });
  }
});

app.get('/', (req, res) => {
  res.json({
    message: 'PDF Insights Platform API - Node.js Version',
    version: '1.0.0',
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
});
