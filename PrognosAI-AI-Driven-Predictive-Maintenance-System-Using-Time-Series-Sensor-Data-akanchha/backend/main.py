from fastapi import FastAPI
from model.load_model import load_all_models
from model.predict import predict_rul
from utils.schema import SensorInput, BatchInput
from database.db import engine, Base, SessionLocal
from database.models import EnginePrediction
from datetime import datetime

app = FastAPI()

# Create DB tables if not exist
Base.metadata.create_all(bind=engine)

# Load ML models once at startup
models = load_all_models()


# =========================
# HOME
# =========================
@app.get("/")
def home():
    return {"message": "PrognosAI API Running"}


# =========================
# SINGLE PREDICTION
# =========================
@app.post("/predict_single")
def predict_single(input_data: SensorInput):

    dataset = input_data.dataset.lower()
    features = input_data.features

    result = predict_rul(models, dataset, features)

    # Save to database
    db = SessionLocal()

    new_record = EnginePrediction(
        engine_id=1,                     # Can be dynamic later
        cycle=1,                         # Can be dynamic later
        predicted_rul=result["rul"],
        status=result["status"],
        created_at=datetime.utcnow()
    )

    db.add(new_record)
    db.commit()
    db.close()

    return result


# =========================
# BATCH PREDICTION
# =========================
@app.post("/predict_batch")
def predict_batch(input_data: BatchInput):

    dataset = input_data.dataset.lower()
    batch = input_data.batch

    db = SessionLocal()

    results = []

    for features in batch:
        try:
            result = predict_rul(models, dataset, features)

            # Save each prediction to DB
            new_record = EnginePrediction(
                engine_id=1,
                cycle=1,
                predicted_rul=result["rul"],
                status=result["status"],
                created_at=datetime.utcnow()
            )

            db.add(new_record)
            results.append(result)

        except Exception as e:
            results.append({"error": str(e)})

    db.commit()
    db.close()

    return {
        "dataset": dataset,
        "results": results
    }