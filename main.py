from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import requests
import concurrent.futures
import urllib.parse

app = FastAPI(title="Phoenix OSINT API - The Ultimate Bypass")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def build_result(platform, username, is_found, method, dork):
    # نجهز رابط جوجل المتقدم كما طلبت
    google_url = f"https://www.google.com/search?q={urllib.parse.quote(dork)}"
    status = "موجود ✅" if is_found else "غير موجود ❌"
    return {
        "platform": platform,
        "url": google_url,
        "status": status,
        "found": is_found,
        "method": method
    }

def check_instagram(username):
    dork = f'site:instagram.com "{username}" OR inurl:"{username}"'
    url = f"https://www.instagram.com/{username}/"
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
    try:
        # فحص إنستجرام المباشر: إذا كان غير موجود يعطي 404، وإذا موجود يعطي 200 أو يحولك لتسجيل الدخول (302)
        res = requests.get(url, headers=headers, allow_redirects=False, timeout=8)
        if res.status_code == 404:
            return build_result("Instagram", username, False, "فحص سيرفر مباشر", dork)
        else:
            return build_result("Instagram", username, True, "فحص سيرفر مباشر", dork)
    except:
        return build_result("Instagram", username, False, "خطأ بالاتصال", dork)

def check_twitter(username):
    dork = f'site:twitter.com OR site:x.com "{username}"'
    # استخدام API بديل ومفتوح لتويتر (vxTwitter) يعطي بيانات دقيقة 100% بدون حظر
    url = f"https://api.vxtwitter.com/{username}"
    try:
        res = requests.get(url, timeout=8)
        # إذا رجع ببيانات بدون كلمة error، فالحساب موجود!
        if res.status_code == 200 and "error" not in res.json():
            return build_result("Twitter (X)", username, True, "API تويتر المفتوح", dork)
        else:
            return build_result("Twitter (X)", username, False, "API تويتر المفتوح", dork)
    except:
        return build_result("Twitter (X)", username, False, "خطأ بالاتصال", dork)

def check_youtube(username):
    dork = f'site:youtube.com "@{username}"'
    url = f"https://www.youtube.com/@{username}"
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
    try:
        res = requests.get(url, headers=headers, timeout=8)
        # يوتيوب صريح جداً، يعطي 404 Not Found إذا كان غير موجود
        if res.status_code == 200 and "404 Not Found" not in res.text:
            return build_result("YouTube", username, True, "فحص سيرفر مباشر", dork)
        else:
            return build_result("YouTube", username, False, "فحص سيرفر مباشر", dork)
    except:
        return build_result("YouTube", username, False, "خطأ بالاتصال", dork)

def check_tiktok(username):
    dork = f'site:tiktok.com "@{username}"'
    # تيك توك يحظر البوتات بشدة، لذلك سنفحص عبر موقع "Urlebird" (مستكشف تيك توك) كوسيط دقيق
    url = f"https://urlebird.com/user/{username}/"
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
    try:
        res = requests.get(url, headers=headers, timeout=8)
        if res.status_code == 200:
            return build_result("TikTok", username, True, "خادم وسيط (Urlebird)", dork)
        else:
            return build_result("TikTok", username, False, "خادم وسيط (Urlebird)", dork)
    except:
        return build_result("TikTok", username, False, "خطأ بالاتصال", dork)

# 1. مسار البحث عن طريق "اليوزر"
@app.get("/api/scan/username/{username}")
def scan_username(username: str):
    results = []
    # تنفيذ الفحوصات في نفس الوقت لسرعة قصوى
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
        f1 = executor.submit(check_instagram, username)
        f2 = executor.submit(check_twitter, username)
        f3 = executor.submit(check_youtube, username)
        f4 = executor.submit(check_tiktok, username)
        
        for future in concurrent.futures.as_completed([f1, f2, f3, f4]):
            results.append(future.result())
            
    # ترتيب النتائج: الموجودة أولاً
    results = sorted(results, key=lambda x: x['found'], reverse=True)
    return {"target": username, "results": results}

# 2. مسار البحث المخصص لفيسبوك (الاسم أو الرقم)
@app.get("/api/scan/facebook/{query}")
def scan_facebook(query: str):
    dork = f'site:facebook.com "{query}"'
    google_url = f"https://www.google.com/search?q={urllib.parse.quote(dork)}"
    
    # فيسبوك لا يسمح بالتأكد من الأسماء أو الأرقام برمجياً بدون تسجيل دخول
    # لذا نعطيك الرابط جاهزاً لتبحث عنه بنفسك في جوجل
    return {"target": query, "results": [{
        "platform": "Facebook",
        "url": google_url,
        "status": "جاهز للبحث 🔍",
        "found": True,
        "method": "توليد كود Dork فقط"
    }]}