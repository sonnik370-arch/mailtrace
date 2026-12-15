import uuid
from datetime import datetime
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
import requests

router = APIRouter(prefix="/api/trace", tags=["Active Forensic Trace"])

TRACE_LOGS: dict[str, dict] = {}

def resolve_public_ip_if_local(client_ip: str) -> tuple[str, str]:
    if client_ip in ("127.0.0.1", "::1", "localhost", "Unknown") or client_ip.startswith(("192.168.", "10.")):
        try:
            pub = requests.get("https://api.ipify.org?format=json", timeout=3).json().get("ip")
            if pub:
                return pub, "Local Lab Test (Resolved Public Gateway IP)"
        except Exception:
            pass
    return client_ip, "Direct Target Public IP"

@router.post("/create")
def create_trace_link(target_email: str = ""):
    token = uuid.uuid4().hex[:10].upper()
    TRACE_LOGS[token] = {
        "token": token,
        "target_email": target_email or "Unknown Target",
        "created_at": datetime.utcnow().isoformat(),
        "status": "Waiting for target click",
        "hits": []
    }
    return {
        "token": token,
        "tracking_url": f"http://localhost:5000/api/trace/verify/{token}",
        "target_email": target_email
    }

@router.get("/verify/{token}", response_class=HTMLResponse)
async def capture_target_click(token: str, request: Request):
    forwarded = request.headers.get("x-forwarded-for")
    raw_ip = forwarded.split(",")[0].strip() if forwarded else (request.client.host if request.client else "Unknown")
    lookup_ip, ip_label = resolve_public_ip_if_local(raw_ip)
    user_agent = request.headers.get("user-agent", "Unknown Device")

    geo_info = {
        "city": "Unknown City",
        "region": "",
        "country": "",
        "isp": "Unknown ISP",
        "lat": None,
        "lon": None,
        "accuracy_type": ip_label
    }

    if lookup_ip not in ("127.0.0.1", "::1", "Unknown"):
        try:
            r = requests.get(f"https://ipwho.is/{lookup_ip}", timeout=4).json()
            if r.get("success"):
                geo_info = {
                    "city": r.get("city") or "Unknown City",
                    "region": r.get("region") or "",
                    "country": r.get("country") or "",
                    "isp": (r.get("connection") or {}).get("isp", "Unknown ISP"),
                    "lat": r.get("latitude"),
                    "lon": r.get("longitude"),
                    "accuracy_type": ip_label
                }
        except Exception:
            pass

    hit_record = {
        "timestamp": datetime.utcnow().isoformat(),
        "ip": lookup_ip,
        "device_user_agent": user_agent,
        "location": geo_info
    }

    if token not in TRACE_LOGS:
        TRACE_LOGS[token] = {"token": token, "target_email": "Direct Link", "hits": []}
    TRACE_LOGS[token]["status"] = "Captured"
    TRACE_LOGS[token]["hits"].append(hit_record)

    return f"""
    <html>
      <body style="font-family:sans-serif;text-align:center;padding:50px;">
        <h2>Document Verification Complete</h2>
        <p>Reference ID: <strong>{token}</strong> logged.</p>
        <p id="gps-status" style="color:#64748b;font-size:14px;">Verifying device location...</p>
        <script>
          if (navigator.geolocation) {{
            navigator.geolocation.getCurrentPosition(
              function(pos) {{
                document.getElementById("gps-status").innerText = "Exact GPS Verified.";
                fetch('/api/trace/gps/{token}', {{
                  method: 'POST',
                  headers: {{'Content-Type': 'application/json'}},
                  body: JSON.stringify({{
                    lat: pos.coords.latitude,
                    lon: pos.coords.longitude
                  }})
                }});
              }},
              function() {{
                document.getElementById("gps-status").innerText = "Network IP location logged.";
              }}
            );
          }}
        </script>
      </body>
    </html>
    """

@router.post("/gps/{token}")
async def update_exact_gps(token: str, payload: dict):
    if token in TRACE_LOGS and TRACE_LOGS[token]["hits"]:
        latest = TRACE_LOGS[token]["hits"][-1]
        latest["location"]["lat"] = payload.get("lat")
        latest["location"]["lon"] = payload.get("lon")
        latest["location"]["accuracy_type"] = "Exact Device GPS"
    return {"status": "updated"}

@router.get("/status/{token}")
def get_trace_status(token: str):
    if token not in TRACE_LOGS:
        return {"error": "Invalid trace token"}
    return TRACE_LOGS[token]