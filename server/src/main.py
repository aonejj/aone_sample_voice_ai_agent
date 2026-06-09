import os
os.environ["TORCH_CPP_LOG_LEVEL"] = "ERROR"
os.environ["USE_NNPACK"] = "0"

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from src.ws import router as ws_router
from src.auth import init_db, register_user, login_user

import torch
torch.set_num_threads(1)
torch.set_num_interop_threads(1)

init_db()

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

class AuthRequest(BaseModel):
    username: str
    password: str

@app.post("/auth/register")
async def register(req: AuthRequest):
    print(">>> register req")
    result = register_user(req.username, req.password)
    if not result["ok"]:
        raise HTTPException(status_code=400, detail=result["error"])
    return {"message": "가입 완료"}

@app.post("/auth/login")
async def login(req: AuthRequest):
    result = login_user(req.username, req.password)
    if not result["ok"]:
        raise HTTPException(status_code=401, detail=result["error"])
    return {"token": result["token"], "username": result["username"]}

app.include_router(ws_router)