#!/usr/bin/env python3
"""
Instagram API Debug Script
This script helps diagnose Instagram API connection issues
"""

import asyncio
import aiohttp
import os
from dotenv import load_dotenv

async def debug_instagram_api():
    """Debug Instagram API setup step by step"""
    load_dotenv()
    
    access_token = os.getenv('INSTAGRAM_ACCESS_TOKEN')
    account_id = os.getenv('INSTAGRAM_ACCOUNT_ID')
    
    print("🔍 Instagram API Debug Tool")
    print("=" * 40)
    
    # Check if credentials exist
    print(f"Access Token: {'✅ Present' if access_token else '❌ Missing'}")
    print(f"Account ID: {account_id if account_id else '❌ Missing'}")
    
    if not access_token:
        print("\n❌ Missing INSTAGRAM_ACCESS_TOKEN")
        print("Get it from: https://developers.facebook.com/tools/explorer/")
        return
    
    if not account_id:
        print("\n❌ Missing INSTAGRAM_ACCOUNT_ID")
        print("We'll try to find your Instagram accounts...")
    
    async with aiohttp.ClientSession() as session:
        
        # Step 1: Test token validity
        print(f"\n🔄 Step 1: Testing access token...")
        try:
            url = "https://graph.facebook.com/v19.0/me"
            params = {'access_token': access_token}
            
            async with session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    print(f"✅ Token valid for user: {data.get('name', 'Unknown')}")
                    print(f"   User ID: {data.get('id')}")
                else:
                    error_text = await response.text()
                    print(f"❌ Token validation failed: {error_text}")
                    return
        except Exception as e:
            print(f"❌ Token test failed: {e}")
            return
        
        # Step 2: Get Facebook pages
        print(f"\n🔄 Step 2: Finding Facebook Pages...")
        try:
            url = "https://graph.facebook.com/v19.0/me/accounts"
            params = {
                'access_token': access_token,
                'fields': 'id,name,access_token'
            }
            
            async with session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    pages = data.get('data', [])
                    
                    if not pages:
                        print("❌ No Facebook Pages found!")
                        print("You need a Facebook Page connected to an Instagram Business account.")
                        print("Create one at: https://www.facebook.com/pages/create/")
                        return
                    
                    print(f"✅ Found {len(pages)} Facebook Page(s):")
                    for page in pages:
                        print(f"   📄 {page['name']} (ID: {page['id']})")
                        
                        # Check Instagram account for each page
                        await check_instagram_account(session, page['id'], page['access_token'])
                        
                else:
                    error_text = await response.text()
                    print(f"❌ Failed to get pages: {error_text}")
                    
        except Exception as e:
            print(f"❌ Pages lookup failed: {e}")
        
        # Step 3: Test the provided account ID if it exists
        if account_id:
            print(f"\n🔄 Step 3: Testing provided account ID...")
            await test_account_id(session, account_id, access_token)

async def check_instagram_account(session, page_id, page_access_token):
    """Check if a Facebook page has an Instagram account"""
    try:
        url = f"https://graph.facebook.com/v19.0/{page_id}"
        params = {
            'access_token': page_access_token,
            'fields': 'instagram_business_account'
        }
        
        async with session.get(url, params=params) as response:
            if response.status == 200:
                data = await response.json()
                instagram_account = data.get('instagram_business_account')
                
                if instagram_account:
                    instagram_id = instagram_account['id']
                    print(f"      📱 Instagram Business Account: {instagram_id}")
                    
                    # Get Instagram account details
                    await get_instagram_details(session, instagram_id, page_access_token)
                else:
                    print(f"      ❌ No Instagram Business account linked")
                    print(f"         Link one at: https://business.facebook.com/")
                    
    except Exception as e:
        print(f"      ❌ Error checking Instagram account: {e}")

async def get_instagram_details(session, instagram_id, access_token):
    """Get details about an Instagram account"""
    try:
        url = f"https://graph.facebook.com/v19.0/{instagram_id}"
        params = {
            'access_token': access_token,
            'fields': 'id,username,account_type,media_count'
        }
        
        async with session.get(url, params=params) as response:
            if response.status == 200:
                data = await response.json()
                print(f"         ✅ Username: @{data.get('username', 'Unknown')}")
                print(f"         ✅ Account Type: {data.get('account_type', 'Unknown')}")
                print(f"         ✅ Media Count: {data.get('media_count', 'Unknown')}")
                print(f"         🎯 USE THIS ID: {instagram_id}")
            else:
                error_text = await response.text()
                print(f"         ❌ Failed to get details: {error_text}")
                
    except Exception as e:
        print(f"         ❌ Error getting details: {e}")

async def test_account_id(session, account_id, access_token):
    """Test if the provided account ID works"""
    try:
        url = f"https://graph.facebook.com/v19.0/{account_id}"
        params = {
            'access_token': access_token,
            'fields': 'id,username,account_type'
        }
        
        async with session.get(url, params=params) as response:
            if response.status == 200:
                data = await response.json()
                print(f"✅ Account ID {account_id} is valid!")
                print(f"   Username: @{data.get('username', 'Unknown')}")
                print(f"   Type: {data.get('account_type', 'Unknown')}")
                
                # Test media endpoint
                await test_media_endpoint(session, account_id, access_token)
                
            else:
                error_text = await response.text()
                print(f"❌ Account ID {account_id} failed: {error_text}")
                
    except Exception as e:
        print(f"❌ Account ID test failed: {e}")

async def test_media_endpoint(session, account_id, access_token):
    """Test if we can access the media endpoint"""
    try:
        url = f"https://graph.facebook.com/v19.0/{account_id}/media"
        params = {
            'access_token': access_token,
            'fields': 'id'
        }
        
        async with session.get(url, params=params) as response:
            if response.status == 200:
                print(f"✅ Media endpoint accessible")
                return True
            else:
                error_text = await response.text()
                print(f"❌ Media endpoint failed: {error_text}")
                return False
                
    except Exception as e:
        print(f"❌ Media endpoint test failed: {e}")
        return False

def print_setup_instructions():
    """Print setup instructions"""
    print("\n" + "=" * 50)
    print("📋 SETUP CHECKLIST")
    print("=" * 50)
    print("1. ✅ Create Facebook Developer App")
    print("   → https://developers.facebook.com/apps/")
    print()
    print("2. ✅ Create Facebook Page")
    print("   → https://www.facebook.com/pages/create/")
    print()
    print("3. ✅ Convert Instagram to Business Account")
    print("   → Instagram Settings > Account > Switch to Professional Account")
    print()
    print("4. ✅ Link Instagram to Facebook Page")
    print("   → https://business.facebook.com/")
    print("   → Settings > Instagram Accounts > Connect Account")
    print()
    print("5. ✅ Get Access Token with Required Permissions")
    print("   → https://developers.facebook.com/tools/explorer/")
    print("   → Required permissions:")
    print("     • instagram_basic")
    print("     • instagram_content_publish") 
    print("     • pages_show_list")
    print("     • pages_read_engagement")
    print()
    print("6. ✅ Update your .env file with:")
    print("   INSTAGRAM_ACCESS_TOKEN=your_long_lived_token")
    print("   INSTAGRAM_ACCOUNT_ID=instagram_business_account_id")

async def main():
    """Main debug function"""
    await debug_instagram_api()
    print_setup_instructions()

if __name__ == "__main__":
    asyncio.run(main())