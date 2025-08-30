import os
from flask import Blueprint, jsonify, current_app
from sqlalchemy import text
from database import db
from ml.sentiment import predict
from nlp.i18n import GeminiTranslator

bp = Blueprint("debug", __name__, url_prefix="/debug")

@bp.get("/selftest")
def selftest():
    if os.getenv("ENABLE_DEBUG_ENDPOINTS", "false").lower() not in ("1","true","yes"):
        return jsonify({"ok": False, "error": "Debug endpoints disabled"}), 403

    out = {}

    try:
        db.session.execute(text("SELECT 1")).scalar()
        out["db"] = True
    except Exception as e:
        out["db"] = f"error: {e}"

    try:
        _ = predict("I am feeling sad today.")
        out["model"] = True
    except Exception as e:
        out["model"] = f"error: {e}"

    try:
        tr = GeminiTranslator()
        _txt, _ = tr.translate_to_en("අද රස වෙනස් වගේ #Pepsi", src="si")
        out["gemini"] = True
    except Exception as e:
        out["gemini"] = f"error: {e}"

    try:
        routes = [{"rule": str(r), "methods": sorted(m for m in r.methods if m in {"GET","POST","PUT","PATCH","DELETE"})}
                  for r in current_app.url_map.iter_rules()]
        out["routes"] = sorted(routes, key=lambda x: x["rule"])
    except Exception as e:
        out["routes"] = f"error: {e}"

    return jsonify({"ok": all(v is True or isinstance(v, list) for v in out.values()), "checks": out})