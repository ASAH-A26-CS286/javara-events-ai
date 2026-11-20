from fastapi import APIRouter, HTTPException, status

router = APIRouter(tags=["sentiment"])


@router.post(
    "/predict-sentiment", summary="Classify the sentiment of a participant feedback"
)
def predict_sentiment():
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, "Not implemented yet")
