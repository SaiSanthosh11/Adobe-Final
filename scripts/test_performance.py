#!/usr/bin/env python3
"""
Performance testing script for Adobe PDF Insights Platform
Tests the core requirement: related sections API must respond in <10 seconds
"""

import asyncio
import time
import json
import aiohttp
import statistics
from typing import List, Dict, Any
from pathlib import Path

BASE_URL = "http://localhost:8000"
TEST_PDF_PATH = Path("test_data/sample.pdf")

class PerformanceTest:
    def __init__(self, base_url: str = BASE_URL):
        self.base_url = base_url
        self.session = None
        
    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
    
    async def upload_test_pdf(self) -> str:
        """Upload a test PDF and return document ID"""
        if not TEST_PDF_PATH.exists():
            raise FileNotFoundError(f"Test PDF not found: {TEST_PDF_PATH}")
            
        with open(TEST_PDF_PATH, 'rb') as f:
            data = aiohttp.FormData()
            data.add_field('file', f, filename='test.pdf', content_type='application/pdf')
            
            async with self.session.post(f"{self.base_url}/api/upload", data=data) as resp:
                if resp.status != 200:
                    raise Exception(f"Upload failed: {resp.status}")
                result = await resp.json()
                return result['document_id']
    
    async def test_related_sections_performance(self, document_id: str, num_tests: int = 10) -> Dict[str, Any]:
        """Test related sections API performance"""
        response_times = []
        
        for i in range(num_tests):
            start_time = time.time()
            
            payload = {
                "document_id": document_id,
                "section_id": f"section_{i % 5}",  # Rotate through different sections
                "max_results": 5
            }
            
            async with self.session.post(f"{self.base_url}/api/related-sections", json=payload) as resp:
                if resp.status == 200:
                    await resp.json()  # Read response
                    response_time = time.time() - start_time
                    response_times.append(response_time)
                    print(f"Test {i+1}/{num_tests}: {response_time:.2f}s")
                else:
                    print(f"Test {i+1}/{num_tests}: Failed with status {resp.status}")
        
        if not response_times:
            return {"error": "All tests failed"}
            
        return {
            "total_tests": len(response_times),
            "avg_response_time": statistics.mean(response_times),
            "min_response_time": min(response_times),
            "max_response_time": max(response_times),
            "median_response_time": statistics.median(response_times),
            "passed_10s_requirement": all(t < 10.0 for t in response_times),
            "response_times": response_times
        }
    
    async def test_accuracy(self, document_id: str) -> Dict[str, Any]:
        """Test accuracy of related sections (manual verification needed)"""
        payload = {
            "document_id": document_id,
            "section_id": "section_0",
            "max_results": 10
        }
        
        async with self.session.post(f"{self.base_url}/api/related-sections", json=payload) as resp:
            if resp.status != 200:
                return {"error": f"Request failed with status {resp.status}"}
                
            result = await resp.json()
            related_sections = result.get('related_sections', [])
            
            return {
                "total_sections_found": len(related_sections),
                "has_snippets": all('snippet' in section for section in related_sections),
                "avg_snippet_length": statistics.mean([len(section.get('snippet', '')) for section in related_sections]) if related_sections else 0,
                "sections": related_sections[:3]  # First 3 for manual review
            }

async def main():
    print("🧪 Starting Performance Tests for Adobe PDF Insights Platform")
    print("=" * 60)
    
    async with PerformanceTest() as tester:
        try:
            # Check if API is available
            async with tester.session.get(f"{BASE_URL}/health") as resp:
                if resp.status != 200:
                    print("❌ API is not available. Make sure the backend is running.")
                    return
            
            print("✅ API is available")
            
            # Upload test PDF (if available)
            if TEST_PDF_PATH.exists():
                print(f"📄 Uploading test PDF: {TEST_PDF_PATH}")
                document_id = await tester.upload_test_pdf()
                print(f"✅ PDF uploaded with ID: {document_id}")
                
                # Test performance
                print("\n🚀 Testing Related Sections Performance...")
                perf_results = await tester.test_related_sections_performance(document_id)
                
                print("\n📊 Performance Results:")
                print(f"  Average Response Time: {perf_results.get('avg_response_time', 0):.2f}s")
                print(f"  Min Response Time: {perf_results.get('min_response_time', 0):.2f}s")
                print(f"  Max Response Time: {perf_results.get('max_response_time', 0):.2f}s")
                print(f"  Median Response Time: {perf_results.get('median_response_time', 0):.2f}s")
                
                requirement_passed = perf_results.get('passed_10s_requirement', False)
                print(f"  ✅ <10s Requirement: {'PASSED' if requirement_passed else '❌ FAILED'}")
                
                # Test accuracy
                print("\n🎯 Testing Accuracy...")
                accuracy_results = await tester.test_accuracy(document_id)
                print(f"  Sections Found: {accuracy_results.get('total_sections_found', 0)}")
                print(f"  Has Snippets: {'✅ Yes' if accuracy_results.get('has_snippets') else '❌ No'}")
                print(f"  Avg Snippet Length: {accuracy_results.get('avg_snippet_length', 0):.0f} chars")
                
            else:
                print(f"⚠️  Test PDF not found at {TEST_PDF_PATH}")
                print("   Please add a test PDF to run full performance tests")
                
        except Exception as e:
            print(f"❌ Test failed: {e}")

if __name__ == "__main__":
    asyncio.run(main())
