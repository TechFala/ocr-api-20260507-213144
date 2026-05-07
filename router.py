import os
import json
import base64
from groq import Groq
from dotenv import load_dotenv

load_dotenv()
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

def encode_image(image_path):
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode('utf-8')

def classificar_imagem(image_path: str):
    base64_image = encode_image(image_path)
    
    # --- AQUI ESTÁ A MUDANÇA: REGRAS EXPLÍCITAS ---
    prompt = """
    Aja como um classificador de documentos para triagem.
    Analise a imagem e retorne APENAS um JSON neste formato:
    {
        "tipo": "CNH" | "CRLV" | "ANTT" | "ENDERECO" | "OUTRO" | "ILEGIVEL",
        "score": 0 a 10,
        "motivo": "explicacao curta"
    }

    REGRAS DE CLASSIFICAÇÃO OBRIGATÓRIAS:
    1. CNH: Carteira Nacional de Habilitação (aberta ou fechada).
    2. CRLV: Documento do Veículo (Verde ou Digital), DPVAT ou IPVA.
    3. ANTT: Certificado ou Adesivo da ANTT/RNTRC.
    4. ENDERECO: Qualquer Conta de Consumo (Luz, Água, Gás, Internet), Boleto Bancário, Fatura de Cartão ou Declaração de Residência.
    """

    try:
        completion = client.chat.completions.create(
            # Usando o modelo mais robusto para entender contexto
            model="llama-3.2-90b-vision-preview", 
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{base64_image}"
                            },
                        },
                    ],
                }
            ],
            temperature=0,
            response_format={"type": "json_object"}
        )
        return json.loads(completion.choices[0].message.content)
    except Exception as e:
        # Tenta fallback se o 90b falhar
        try:
             completion = client.chat.completions.create(
                model="meta-llama/llama-4-scout-17b-16e-instruct", 
                messages=[
                    {"role": "user", "content": [{"type": "text", "text": prompt}, {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"}}]}
                ],
                temperature=0,
                response_format={"type": "json_object"}
            )
             return json.loads(completion.choices[0].message.content)
        except:
            print(f"Erro Router Groq: {e}")
            return {"tipo": "ERRO", "score": 0, "motivo": str(e)}