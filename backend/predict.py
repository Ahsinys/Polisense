"""POST /api/predict and GET /api/model/active. Income and expenses are never logged."""
from flask import Blueprint, current_app, jsonify, request

from backend.impact import predict_impact, validate
from backend.ml.store import load_active_model

predict_bp = Blueprint("predict", __name__)


def _active():
    return load_active_model(current_app.config["DATABASE"])


@predict_bp.post("/api/predict")
def predict():
    try:
        data = validate(request.get_json(silent=True))
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    model = _active()
    if model is None:
        return jsonify(error="No trained model. Run: python -m backend.ml.train"), 503
    return jsonify(predict_impact(data["expenses"], data["pct"], model))


@predict_bp.get("/api/model/active")
def active_model():
    model = _active()
    if model is None:
        return jsonify(error="No trained model"), 404
    return jsonify(version=model["version"], data_up_to=model["data_to"],
                   categories={n: {k: c[k] for k in ("alpha", "beta", "std_err", "lag", "path")}
                               for n, c in model["categories"].items()})
