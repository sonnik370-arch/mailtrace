import base64
import urllib.parse
import requests

def capture_cloud_url_screenshot(target_url: str) -> dict:
    if not target_url:
        return {"available": False, "reason": "No URL provided"}

    clean_url = target_url.strip()
    if not clean_url.startswith(("http://", "https://")):
        clean_url = "http://" + clean_url

    # 1. Primary: Cloud Remote Browser Isolation API (Microlink Cloud Sandbox)
    # Renders the page inside an isolated cloud headless browser and returns a PNG screenshot
    try:
        encoded = urllib.parse.quote(clean_url, safe="")
        api_url = f"https://api.microlink.io/?url={encoded}&screenshot=true&meta=false&embed=screenshot.url"
        resp = requests.get(api_url, timeout=15)

        if resp.status_code == 200 and resp.headers.get("content-type", "").startswith("image/"):
            b64_img = base64.b64encode(resp.content).decode("utf-8")
            mime = resp.headers.get("content-type", "image/png")
            return {
                "available": True,
                "url": clean_url,
                "sandbox_engine": "Cloud Headless Browser Sandbox (Isolated)",
                "image_data_url": f"data:{mime};base64,{b64_img}"
            }
    except Exception:
        pass

    # 2. Fallback: Secondary Cloud Screenshot Service (WordPress mShots)
    try:
        encoded_mshot = urllib.parse.quote(clean_url, safe="")
        mshot_url = f"https://s.wordpress.com/mshots/v1/{encoded_mshot}?w=1200"
        resp2 = requests.get(mshot_url, timeout=12)
        if resp2.status_code == 200 and resp2.headers.get("content-type", "").startswith("image/"):
            b64_img = base64.b64encode(resp2.content).decode("utf-8")
            mime = resp2.headers.get("content-type", "image/jpeg")
            return {
                "available": True,
                "url": clean_url,
                "sandbox_engine": "Cloud Web Snapshot Sandbox (Isolated)",
                "image_data_url": f"data:{mime};base64,{b64_img}"
            }
    except Exception:
        pass

    return {
        "available": False,
        "url": clean_url,
        "reason": "Target site unreachable, offline, or blocked cloud sandbox capture"
    }