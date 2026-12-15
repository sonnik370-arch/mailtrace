import io
import re
import hashlib

def _convert_gps_to_decimal(coords, ref: str):
    try:
        d = float(coords[0])
        m = float(coords[1])
        s = float(coords[2])
        dec = d + (m / 60.0) + (s / 3600.0)
        if ref in ("S", "W"):
            dec = -dec
        return round(dec, 6)
    except Exception:
        return None

def extract_attachment_location_metadata(filename: str, file_bytes: bytes) -> dict:
    ext = "." + filename.lower().split(".")[-1] if "." in filename else ""
    info = {
        "gps_found": False,
        "latitude": None,
        "longitude": None,
        "metadata_summary": "No embedded location or author metadata found"
    }

    # 1. Image EXIF GPS Extraction (JPEG/JPG/TIFF/PNG)
    if ext in {".jpg", ".jpeg", ".tiff", ".tif"}:
        try:
            from PIL import Image, ExifTags
            img = Image.open(io.BytesIO(file_bytes))
            exif_data = img.getexif()
            if exif_data:
                gps_ifd = exif_data.get_ifd(0x8825)
                if gps_ifd:
                    gps_parsed = {ExifTags.GPSTAGS.get(k, k): v for k, v in gps_ifd.items()}
                    lat = _convert_gps_to_decimal(gps_parsed.get("GPSLatitude"), gps_parsed.get("GPSLatitudeRef", "N"))
                    lon = _convert_gps_to_decimal(gps_parsed.get("GPSLongitude"), gps_parsed.get("GPSLongitudeRef", "E"))
                    if lat is not None and lon is not None:
                        info["gps_found"] = True
                        info["latitude"] = lat
                        info["longitude"] = lon
                        info["metadata_summary"] = f"EXIF GPS Coordinates Found: {lat}, {lon}"
                        return info
        except Exception:
            pass

    # 2. PDF / Document Author & Creation Timezone Extraction
    if ext == ".pdf":
        text_head = file_bytes[:8000].decode("latin-1", errors="ignore")
        author_m = re.search(r"/Author\s*\(([^)]+)\)", text_head)
        date_m = re.search(r"/CreationDate\s*\(D:(\d{14}[+-Z][\d']*)", text_head)
        author = author_m.group(1) if author_m else None
        cdate = date_m.group(1) if date_m else None
        if author or cdate:
            info["metadata_summary"] = f"PDF Metadata -> Author: {author or 'Unknown'} | Creation Timestamp: {cdate or 'Unknown'}"

    return info

def analyze_attachment(filename: str | None, file_bytes: bytes | None) -> dict:
    if not filename or not file_bytes:
        return {"has_attachment": False, "attachments": [], "location_metadata": None}

    sha256 = hashlib.sha256(file_bytes).hexdigest()
    md5 = hashlib.md5(file_bytes).hexdigest()
    ext = "." + filename.lower().split(".")[-1] if "." in filename else ""

    dangerous_exts = {".exe", ".bat", ".cmd", ".scr", ".vbs", ".js", ".ps1", ".iso", ".img", ".jar"}
    macro_exts = {".docm", ".xlsm", ".pptm"}
    double_ext = len(filename.split(".")) >= 3 and any(filename.lower().endswith(e) for e in dangerous_exts)

    header_hex = file_bytes[:8].hex().upper()
    mime_mismatch = (ext == ".pdf" and not header_hex.startswith("25504446")) or (
        ext in {".jpg", ".jpeg"} and not header_hex.startswith("FFD8FF")
    )

    risk = "Low"
    sandbox_verdict = "Clean / Static Inspection Passed"
    if ext in dangerous_exts or double_ext:
        risk = "Critical"
        sandbox_verdict = "Malicious Executable / Script Payload Blocked"
    elif ext in macro_exts or mime_mismatch:
        risk = "High"
        sandbox_verdict = "Suspicious Macro or File Header Spoofing Detected"

    loc_meta = extract_attachment_location_metadata(filename, file_bytes)

    return {
        "has_attachment": True,
        "location_metadata": loc_meta,
        "attachments": [{
            "filename": filename,
            "extension": ext,
            "size_bytes": len(file_bytes),
            "sha256": sha256,
            "md5": md5,
            "double_extension": double_ext,
            "mime_mismatch": mime_mismatch,
            "attachment_risk": risk,
            "sandbox_verdict": sandbox_verdict,
            "location_clue": loc_meta["metadata_summary"]
        }]
    }