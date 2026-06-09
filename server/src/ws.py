from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from src.sessionManager import session_manager
from src.auth import verify_token

router = APIRouter()

@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket, token: str = Query(...)):
    user_info = verify_token(token)
    if not user_info:
        await websocket.close(code=4001)
        return

    await websocket.accept()
    user_id = str(user_info["user_id"])
    username = user_info["username"]

    print(f"on_join++ user={username}")
    session = await session_manager.on_join(user_id, username, websocket)
    print("on_join--")
    try:
        while True:
            data = await websocket.receive()

            if data["type"] == "websocket.disconnect":
                print("WebSocket disconnect received")
                break

            if "text" in data:
                await session.on_recv_text(data["text"])
            elif "bytes" in data:
                await session.on_recv_pcm(data["bytes"])

    except WebSocketDisconnect:
        print("WebSocket disconnected")
    except Exception as e:
        print(f"Error: {e}")
    finally:        
        await session.on_disconnect()
        await session_manager.on_leave(user_id)
        print("client disconnected")