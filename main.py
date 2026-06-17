import os
from pathlib import Path
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from langchain_core.messages import AIMessage, HumanMessage
from pydantic import BaseModel
load_dotenv()
app = FastAPI(title='URJC RAG API', description='API Backend para el consultor de normativas académicas URJC con el agente Axel')
app.add_middleware(CORSMiddleware, allow_origins=['*'], allow_credentials=True, allow_methods=['*'], allow_headers=['*'])

class ChatRequest(BaseModel):
    question: str
    chat_history: list
    agent: str

@app.get('/api/status')
def get_status():
    vectorstore_path = Path(__file__).resolve().parent / 'vectorstore' / 'faiss_index.faiss'
    db_exists = vectorstore_path.exists()
    return {'db_exists': db_exists, 'model_name': os.getenv('MODEL_NAME', 'openai/gpt-oss-120b')}

@app.post('/api/chat')
def chat(request: ChatRequest):
    api_key = os.getenv('GROQ_API_KEY')
    if not api_key:
        raise HTTPException(status_code=400, detail='GROQ_API_KEY no encontrada. Configure el archivo .env en el servidor.')
    model_name = os.getenv('MODEL_NAME', 'openai/gpt-oss-120b')
    vectorstore_path = Path(__file__).resolve().parent / 'vectorstore' / 'faiss_index.faiss'
    if not vectorstore_path.exists():
        raise HTTPException(status_code=400, detail='La base de datos vectorial no ha sido indexada. Ejecute la indexación primero.')
    formatted_history = []
    for msg in request.chat_history:
        role = msg.get('role')
        content = msg.get('content')
        if role == 'human':
            formatted_history.append(HumanMessage(content=content))
        elif role == 'ai':
            formatted_history.append(AIMessage(content=content))
    try:
        if request.agent == 'Axel':
            from src.axel.F_Axel_Agent import Axel_Agent
            agent = Axel_Agent(api_key=api_key, model_name=model_name, temperature=0.0)
            result = agent.query(request.question, chat_history=formatted_history)
        else:
            from src.rag.F_RAG_Service import RAG_Service
            rag = RAG_Service(api_key=api_key, model_name=model_name, temperature=0.0)
            result = rag.query(request.question, chat_history=formatted_history)
        sources = []
        for doc in result.get('source_documents', []):
            sources.append({'filename': doc.metadata.get('filename', 'Desconocido'), 'page': doc.metadata.get('page', 0), 'link': doc.metadata.get('link', ''), 'snippet': doc.page_content})
        return {'answer': result['answer'], 'sources': sources}
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f'Error al procesar consulta: {str(e)}')
dist_dir = Path(__file__).resolve().parent / 'frontend' / 'dist'
if dist_dir.exists():
    app.mount('/', StaticFiles(directory=dist_dir, html=True), name='static')