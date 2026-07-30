#!/usr/bin/env python3
"""
Test script for image generation functionality
Run with: uv run test_image_generation.py
"""

import asyncio
import os
import sys
from pathlib import Path
from dotenv import load_dotenv
import aiohttp

# Add the current directory to Python path for imports
sys.path.insert(0, str(Path(__file__).parent))

from main import ContentGeneratorAgent

async def download_and_save_image(image_url: str, filename: str = "generated_image.jpg"):
    """Download image from URL and save locally for inspection"""
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(image_url) as response:
                if response.status == 200:
                    content = await response.read()
                    with open(filename, 'wb') as f:
                        f.write(content)
                    return True
                else:
                    print(f"Failed to download image: HTTP {response.status}")
                    return False
    except Exception as e:
        print(f"Error downloading image: {e}")
        return False

async def test_image_generation():
    """Test the complete content + image generation workflow"""
    print("🎨 Testing Image Generation Workflow")
    print("=" * 50)
    
    load_dotenv()
    api_key = os.getenv('OPENAI_API_KEY')
    
    if not api_key:
        print("❌ OPENAI_API_KEY not found in environment")
        return False
    
    try:
        # Initialize generator
        generator = ContentGeneratorAgent(api_key)
        
        # Health check
        print("🔍 Checking OpenAI API connection...")
        is_healthy = await generator.health_check()
        if not is_healthy:
            print("❌ OpenAI API health check failed")
            return False
        print("✅ OpenAI API connection successful")
        
        # Generate content with image
        print("\n🔄 Generating content and image...")
        content = await generator.execute({})
        
        # Display results
        print(f"\n📝 Generated Text:")
        print(f"   {content.text}")
        print(f"\n📱 Hashtags: {' '.join(content.hashtags)}")
        print(f"🏷️  Content Type: {content.content_type}")
        print(f"📊 Text Length: {len(content.text)} characters")
        
        # Check image generation
        if hasattr(content, 'image_url') and content.image_url:
            print(f"\n🖼️  Image Generation: ✅ SUCCESS")
            print(f"🔗 Image URL: {content.image_url}")
            
            # Download and save image locally
            print("\n📥 Downloading image for inspection...")
            image_filename = f"test_image_{content.generated_at.strftime('%Y%m%d_%H%M%S')}.jpg"
            
            download_success = await download_and_save_image(content.image_url, image_filename)
            if download_success:
                print(f"✅ Image saved as: {image_filename}")
                print("👀 Open the image file to see the generated visual")
            else:
                print("❌ Failed to download image")
            
            return True
            
        else:
            print(f"\n🖼️  Image Generation: ❌ FAILED")
            print("   No image URL generated")
            return False
            
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        return False

async def test_image_prompt_variations():
    """Test different content themes to see image variety"""
    print("\n🔄 Testing Image Variety Across Themes")
    print("=" * 50)
    
    load_dotenv()
    api_key = os.getenv('OPENAI_API_KEY')
    generator = ContentGeneratorAgent(api_key)
    
    themes_to_test = 3  # Test 3 different generations
    successful_images = 0
    
    for i in range(themes_to_test):
        try:
            print(f"\n🎯 Generation {i+1}/{themes_to_test}")
            content = await generator.execute({})
            
            print(f"📝 Text: {content.text[:100]}...")
            
            if hasattr(content, 'image_url') and content.image_url:
                print(f"🖼️  Image: ✅ Generated")
                successful_images += 1
                
                # Save each image with unique name
                image_filename = f"test_variety_{i+1}.jpg"
                await download_and_save_image(content.image_url, image_filename)
                print(f"💾 Saved as: {image_filename}")
            else:
                print(f"🖼️  Image: ❌ Failed")
                
        except Exception as e:
            print(f"❌ Generation {i+1} failed: {e}")
    
    print(f"\n📊 Results: {successful_images}/{themes_to_test} images generated successfully")
    return successful_images == themes_to_test

async def main():
    """Run image generation tests"""
    print("🚀 TechTrvlr Image Generation Test Suite")
    print("=" * 50)
    
    tests = [
        ("Single Image Generation", test_image_generation),
        ("Image Variety Test", test_image_prompt_variations),
    ]
    
    results = {}
    
    for test_name, test_func in tests:
        try:
            print(f"\n{'='*50}")
            result = await test_func()
            results[test_name] = result
        except Exception as e:
            print(f"❌ {test_name} crashed: {e}")
            results[test_name] = False
    
    # Summary
    print(f"\n{'='*50}")
    print("📊 Test Results Summary:")
    print("-" * 30)
    
    all_passed = True
    for test_name, passed in results.items():
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{test_name}: {status}")
        if not passed:
            all_passed = False
    
    print("-" * 30)
    overall_status = "✅ ALL TESTS PASSED" if all_passed else "❌ SOME TESTS FAILED"
    print(f"Overall: {overall_status}")
    
    if all_passed:
        print("\n🎉 Image generation is working perfectly!")
        print("💡 Your agent can now create engaging visual content")
        print("📸 Check the saved image files to see the results")
    else:
        print("\n🔧 Image generation needs attention")
        print("💡 Check your OpenAI API key and DALL-E access")

if __name__ == "__main__":
    asyncio.run(main())