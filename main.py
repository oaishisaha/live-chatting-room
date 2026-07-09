from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Depends
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from typing import List
import models
from database import engine, SessionLocal

# Build the database tables
models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Pinnacle Real-Time Chat API ✨")

# --- NEW: The Database Key ---
# This safely opens a connection to SQLite and closes it when done
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
# -----------------------------

class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def broadcast(self, message: str):
        for connection in self.active_connections:
            await connection.send_text(message)

manager = ConnectionManager()

@app.get("/")
async def get_interface():
    return FileResponse("index.html")

# Notice we added `db: Session = Depends(get_db)` to give the tunnel access to SQLite
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket, db: Session = Depends(get_db)):
    await manager.connect(websocket)
    
    # --- NEW: Load Chat History ---
    # When someone joins, fetch all past messages from the database and send them
    chat_history = db.query(models.Message).order_by(models.Message.id.asc()).all()
    for msg in chat_history:
        await websocket.send_text(f"📖 {msg.username}: {msg.text}")
    # ------------------------------

    try:
        while True:
            data = await websocket.receive_text()
            
            # Split the incoming string into Name and Text (using the new " : " separator)
            if " : " in data:
                user_part, text_part = data.split(" : ", 1)
            else:
                user_part, text_part = "Anon", data
                
            # 1. Save the user's original message to SQLite
            new_record = models.Message(username=user_part, text=text_part)
            db.add(new_record)
            db.commit()
            
            # 2. Broadcast the user's message to the UI
            await manager.broadcast(data)
            
            # --- NEW: THE SMART SERVER LOGIC ---
            # If the server detects the /nexus command, it wakes up and responds
            if text_part.startswith("/nexus "):
                query = text_part.replace("/nexus ", "")
                
                # In the future, you can plug a real Machine Learning API here!
                bot_response = f"Transmission received, {user_part}. Processing parameters for: [{query}]"
                
                # Save the Bot's response to the database
                bot_record = models.Message(username="SYSTEM", text=bot_response)
                db.add(bot_record)
                db.commit()
                
                # Broadcast the Bot's response back down the tunnel
                await manager.broadcast(f"SYSTEM : {bot_response}")
            # -----------------------------------
            
    except WebSocketDisconnect:
        manager.disconnect(websocket)
        await manager.broadcast("SYSTEM : Connection terminated.")