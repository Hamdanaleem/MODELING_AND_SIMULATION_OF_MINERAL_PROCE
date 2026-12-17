"""Single-command launcher for ModSim Lab mineral processing simulators."""

import uvicorn

if __name__ == "__main__":
    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=False)
