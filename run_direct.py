import os
import sys
import httpx
import asyncio
import json
import uuid

# Importando a lógica do nosso sistema
from router import classificar_imagem
from processor import process_document
from schemas import CNHSchema, CRLVSchema, ANTTSchema, EnderecoSchema

async def processar_entrada(entrada: str):
    print(f"\n🚀 Iniciando processamento...")
    
    arquivo_para_processar = ""
    eh_arquivo_temporario = False

    # --- CENÁRIO A: É UM LINK DA INTERNET ---
    if entrada.startswith("http"):
        print(f"   -> Modo: URL ({entrada[:40]}...)")
        arquivo_para_processar = f"temp_{uuid.uuid4()}.jpg"
        eh_arquivo_temporario = True
        
        # Fingir ser um navegador para não ser bloqueado
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }

        try:
            async with httpx.AsyncClient(follow_redirects=True) as client:
                resp = await client.get(entrada, headers=headers, timeout=30.0)
                
                if resp.status_code != 200:
                    print(f"\n❌ ERRO FATAL AO BAIXAR IMAGEM:")
                    print(f"   Status Code: {resp.status_code}")
                    print(f"   Mensagem: {resp.text[:200]}")
                    return
                
                with open(arquivo_para_processar, "wb") as f:
                    f.write(resp.content)
        except Exception as e:
            print(f"❌ Erro de conexão: {e}")
            return

    # --- CENÁRIO B: É UM ARQUIVO LOCAL ---
    else:
        print(f"   -> Modo: Arquivo Local")
        entrada = entrada.replace('"', '').replace("'", "")
        
        if not os.path.exists(entrada):
            print(f"❌ Erro: O arquivo não existe no caminho: {entrada}")
            return
        arquivo_para_processar = entrada

    # --- INÍCIO DA IA ---
    try:
        # 1. Triagem
        print(f"🔍 [1/2] Analisando imagem: {arquivo_para_processar} ...")
        triagem = classificar_imagem(arquivo_para_processar)
        tipo = triagem.get("tipo")
        score = triagem.get("score", 0)
        
        print(f"   -> Detectado: {tipo} (Qualidade: {score}/10)")

        if score < 4:
            print(f"⛔ Imagem rejeitada. Motivo: {triagem.get('motivo')}")
            return

        # 2. Mapa de Decisão (AQUI ESTAVA O SEU ERRO)
        schema_map = {
            "CNH": CNHSchema,
            "CRLV": CRLVSchema,
            "DPVAT": CRLVSchema,  # <--- AGORA O DPVAT VAI USAR O PROCESSADOR DO CRLV
            "ANTT": ANTTSchema,
            "ENDERECO": EnderecoSchema
        }

        if tipo in schema_map:
            print(f"🧠 [2/2] Extraindo dados com Groq ({tipo})...")
            dados = process_document(arquivo_para_processar, schema_map[tipo])
            
            print("\n" + "⬇" * 20)
            print(json.dumps(dados, indent=4, ensure_ascii=False))
            print("⬆" * 20 + "\n")
        else:
            print(f"⚠️ Tipo '{tipo}' identificado, mas sem processador configurado.")

    finally:
        # Limpeza do arquivo temporário
        if eh_arquivo_temporario and os.path.exists(arquivo_para_processar):
            os.remove(arquivo_para_processar)

if __name__ == "__main__":
    if len(sys.argv) > 1:
        entrada_user = sys.argv[1]
    else:
        entrada_user = input("🔗 Cole o LINK ou o CAMINHO DO ARQUIVO: ").strip()

    if entrada_user:
        asyncio.run(processar_entrada(entrada_user))
    else:
        print("Entrada vazia.")