from fastapi import FastAPI

app = FastAPI(title="Quality Inspection API")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
