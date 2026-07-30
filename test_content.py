#!/usr/bin/env python3
"""
Test script for TechTrav Instagram Content Agent
Run with: uv run test_content.py
"""

import asyncio
import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Add the current directory to Python path for imports
sys.path.insert(0, str(Path(__file__).parent))

from main import (
    ContentGeneratorAgent, 
    InstagramAgent, 
    ContentStorageAgent, 
    MCPOrchestrator,
    load_config
)

async def test_content_generation():
    """Test content generation functionality"""
    print("🔄 Testing Content Generation...")
    
    try:
        load_dotenv()
        api_key = os.getenv('OPENAI_API_KEY')
        
        if not api_key:
            print("❌ OPENAI_API_KEY not found in environment")
            return False
            
        generator = ContentGeneratorAgent(api_key)
        
        # Health check first
        is_healthy = await generator.health_check()
        print(f"🔍 Health Check: {'✅ Passed' if is_healthy else '❌ Failed'}")
        
        if not is_healthy:
            return False
            
        # Generate content
        content = await generator.execute({})
        
        print(f"\n🎯 Generated Content:")
        print(f"📝 Text: {content.text}")
        print(f"📱 Hashtags: {' '.join(content.hashtags)}")
        print(f"🏷️  Type: {content.content_type}")
        print(f"⏰ Generated: {content.generated_at}")
        print(f"📊 Length: {len(content.text)} characters")
        
        # Validate content
        if len(content.text) > 2200:
            print("⚠️  Warning: Content exceeds Instagram character limit")
        
        return True
        
    except Exception as e:
        print(f"❌ Content generation failed: {e}")
        return False

async def test_instagram_connection():
    """Test Instagram API connection (without posting)"""
    print("\n🔄 Testing Instagram Connection...")
    
    try:
        load_dotenv()
        access_token = os.getenv('INSTAGRAM_ACCESS_TOKEN')
        account_id = os.getenv('INSTAGRAM_ACCOUNT_ID')
        
        if not access_token or not account_id:
            print("❌ Instagram credentials not found in environment")
            return False
            
        instagram_agent = InstagramAgent(access_token, account_id)
        
        # Health check
        is_healthy = await instagram_agent.health_check()
        print(f"🔍 Instagram API Health: {'✅ Connected' if is_healthy else '❌ Connection Failed'}")
        
        return is_healthy
        
    except Exception as e:
        print(f"❌ Instagram connection test failed: {e}")
        return False

async def test_storage():
    """Test storage functionality"""
    print("\n🔄 Testing Storage...")
    
    try:
        storage_agent = ContentStorageAgent("test_content_history.json")
        
        # Health check
        is_healthy = await storage_agent.health_check()
        print(f"🔍 Storage Health: {'✅ Ready' if is_healthy else '❌ Failed'}")
        
        if not is_healthy:
            return False
            
        # Test storage with dummy data
        from main import ContentItem
        from datetime import datetime
        
        test_content = ContentItem(
            text="Test content for storage",
            hashtags=["#Test", "#Storage"],
            content_type="test",
            generated_at=datetime.now()
        )
        
        test_post_result = {
            "success": True,
            "post_id": "test_12345",
            "message": "Test post",
            "content_length": len("Test content for storage")
        }
        
        result = await storage_agent.execute({
            'content': test_content,
            'post_result': test_post_result
        })
        
        print(f"📊 Storage Result: {result}")
        
        # Clean up test file
        if os.path.exists("test_content_history.json"):
            os.remove("test_content_history.json")
            
        return result.get('success', False)
        
    except Exception as e:
        print(f"❌ Storage test failed: {e}")
        return False

async def test_full_workflow():
    """Test the complete workflow (without actual posting)"""
    print("\n🔄 Testing Full Workflow...")
    
    try:
        config = load_config()
        orchestrator = MCPOrchestrator(config)
        
        # Health check all components
        health_status = await orchestrator.health_check_all()
        print(f"🔍 System Health Check:")
        for component, status in health_status.items():
            print(f"  {component}: {'✅' if status else '❌'}")
        
        if not all(health_status.values()):
            print("❌ Some components are unhealthy. Cannot proceed with full workflow test.")
            return False
        
        print("\n📝 Note: Skipping actual Instagram posting in test mode")
        print("✅ All components are healthy and ready for production")
        
        return True
        
    except Exception as e:
        print(f"❌ Full workflow test failed: {e}")
        return False

async def main():
    """Run all tests"""
    print("🚀 TechTrav Instagram Agent - Test Suite")
    print("=" * 50)
    
    tests = [
        ("Content Generation", test_content_generation),
        ("Instagram Connection", test_instagram_connection),
        ("Storage", test_storage),
        ("Full Workflow", test_full_workflow),
    ]
    
    results = {}
    
    for test_name, test_func in tests:
        try:
            result = await test_func()
            results[test_name] = result
        except Exception as e:
            print(f"❌ {test_name} crashed: {e}")
            results[test_name] = False
    
    # Summary
    print("\n" + "=" * 50)
    print("📊 Test Results Summary:")
    print("-" * 25)
    
    all_passed = True
    for test_name, passed in results.items():
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{test_name}: {status}")
        if not passed:
            all_passed = False
    
    print("-" * 25)
    overall_status = "✅ ALL TESTS PASSED" if all_passed else "❌ SOME TESTS FAILED"
    print(f"Overall: {overall_status}")
    
    if all_passed:
        print("\n🎉 Your agent is ready for deployment!")
        print("💡 To run the agent: uv run python main.py")
    else:
        print("\n🔧 Please fix the failing tests before deployment.")
        print("💡 Check your .env file and API credentials.")

if __name__ == "__main__":
    asyncio.run(main())