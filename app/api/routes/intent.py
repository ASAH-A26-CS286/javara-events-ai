from fastapi import APIRouter, HTTPException, status

router = APIRouter(tags=["intent"])


@router.post("/predict-intent", summary="Classify the intent of a participant message")
def predict_intent():
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, "Not implemented yet")
