import os
import shutil
import uuid
import httpx
from fastapi import FastAPI, UploadFile, File, Header, HTTPException, BackgroundTasks
from pydantic import BaseModel
from dotenv import load_dotenv

# Importa a lógica que já criamos
from router import classificar_imagem
from processor import process_document
from schemas import CNHSchema, CRLVSchema, ANTTSchema, EnderecoSchema

load_dotenv()

app = FastAPI(title="API OCR Documentos")
UPLOAD_DIR = "temp_uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Modelo para receber JSON de URL
class ImageURL(BaseModel):
    url: str

def cleanup(path: str):
    """Apaga arquivo temporário."""
    if os.path.exists(path):
        os.remove(path)

def executar_logica_ocr(filepath: str):
    """Centraliza a inteligência (Router -> Processor)."""
    print(f"[{filepath}] 1. Triagem...")
    triagem = classificar_imagem(filepath)
    tipo = triagem.get("tipo")
    score = triagem.get("score", 0)
    
    if score < 4:
        return {"status": "rejeitado", "motivo": "Baixa qualidade", "triagem": triagem}

    # === AQUI ESTAVA FALTANDO A CORREÇÃO ===
    schema_map = {
        "CNH": CNHSchema,
        "CRLV": CRLVSchema,
        "DPVAT": CRLVSchema,  # <--- AGORA A API ACEITA DPVAT!
        "ANTT": ANTTSchema,
        "ENDERECO": EnderecoSchema
    }
    
    if tipo in schema_map:
        print(f"[{filepath}] 2. Extraindo {tipo}...")
        dados = process_document(filepath, schema_map[tipo])
        if dados:
            return {"status": "sucesso", "tipo": tipo, "dados": dados}
        else:
            return {"status": "erro", "motivo": "Falha na extração Groq", "triagem": triagem}
    
    return {"status": "erro", "motivo": "Documento desconhecido", "triagem": triagem}

# --- ROTA 1: UPLOAD DE ARQUIVO ---
@app.post("/webhook/processar")
async def processar_arquivo(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    x_api_key: str = Header(None)
):
    if x_api_key != os.getenv("API_SECRET"):
        raise HTTPException(status_code=401, detail="Senha Incorreta")

    ext = file.filename.split(".")[-1]
    filename = f"{uuid.uuid4()}.{ext}"
    filepath = os.path.join(UPLOAD_DIR, filename)
    
    with open(filepath, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    try:
        resultado = executar_logica_ocr(filepath)
        return resultado
    finally:
        background_tasks.add_task(cleanup, filepath)

# --- ROTA 2: VIA URL ---
@app.post("/webhook/processar-url")
async def processar_url(
    background_tasks: BackgroundTasks,
    body: ImageURL,
    x_api_key: str = Header(None)
):
    if x_api_key != os.getenv("API_SECRET"):
        raise HTTPException(status_code=401, detail="Senha Incorreta")

    # Baixa a imagem
    filename = f"url_{uuid.uuid4()}.jpg"
    filepath = os.path.join(UPLOAD_DIR, filename)
    
    # Simula navegador para não ser bloqueado
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    
    try:
        async with httpx.AsyncClient(follow_redirects=True) as client:
            resp = await client.get(body.url, headers=headers, timeout=30.0)
            if resp.status_code != 200:
                return {"erro": f"Não consegui baixar a imagem. Status: {resp.status_code}"}
            with open(filepath, "wb") as f:
                f.write(resp.content)

        # Processa
        resultado = executar_logica_ocr(filepath)
        return resultado
    except Exception as e:
        return {"erro": f"Falha no download: {str(e)}"}
    finally:
        background_tasks.add_task(cleanup, filepath)