import asyncio

from typing import Dict, Optional
from src.session import Session

class SessionManager:
    def __init__(self):
        self.sessions: Dict[str, Session] = {}
    
    def _add_session(self, user_id: str, session: Session):
        self.sessions[user_id] = session
    
    def _remove_session(self, user_id: str):
        self.sessions.pop(user_id, None)
    
    def _get_session(self, user_id: str) -> Optional[Session]:
        return self.sessions.get(user_id)

    async def on_join(self, user_id: str, username: str, websocket) -> Session:
        print("on_join")
        session = Session(user_id, username, websocket)
        task = asyncio.create_task(self._initialize_session_task(session))
        self._add_session(user_id, session)
        print(f"User {username} joined")
        return session

    async def on_leave(self, user_id: str):
        print("on_leave")
        session = self._get_session(user_id)
        if session:
            self._remove_session(user_id)
            print(f"User {user_id} left")

    async def _initialize_session_task(self, session: Session):
        await session.initialize_engines()
        await session.send_user_speaking()

session_manager = SessionManager()
