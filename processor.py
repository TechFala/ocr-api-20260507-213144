import json
import os
import base64
from groq import Groq
from dotenv import load_dotenv
from PIL import Image
import io

load_dotenv()
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

MODELOS_ATIVOS = [
    "meta-llama/llama-4-scout-17b-16e-instruct", 
    "llama-3.2-90b-vision-preview",
]

def encode_image_pil(image_obj):
    buffer = io.BytesIO()
    image_obj.save(buffer, format="JPEG")
    return base64.b64encode(buffer.getvalue()).decode('utf-8')

def encode_image_path(image_path):
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode('utf-8')

def chamar_groq(base64_img, prompt_sistema, prompt_usuario="Analise."):
    for modelo in MODELOS_ATIVOS:
        try:
            completion = client.chat.completions.create(
                model=modelo,
                messages=[
                    {"role": "system", "content": prompt_sistema},
                    {"role": "user", "content": [{"type": "text", "text": prompt_usuario}, {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{base64_img}"}}]}
                ],
                temperature=0,
                response_format={"type": "json_object"}
            )
            return json.loads(completion.choices[0].message.content)
        except Exception:
            continue
    print("❌ Falha na IA Groq.")
    return None

def process_document(image_path: str, model_class):
    print("   ...Lendo documento inteiro...")
    img_original = Image.open(image_path)
    base64_full = encode_image_path(image_path)
    
    schema_json = json.dumps(model_class.model_json_schema(), indent=2)
    system_prompt = f"Extraia JSON seguindo: {schema_json}. Se ilegível, null."
    
    dados_iniciais = chamar_groq(base64_full, system_prompt, "Extraia todos os dados.") or {}
    
    if not dados_iniciais: return None
    
    width, height = img_original.size

    # === LÓGICA CNH ===
    if "CNH" in str(model_class):
        if not dados_iniciais.get("renach"):
            crop = img_original.crop((0, int(height * 0.75), width, height))
            d = chamar_groq(encode_image_pil(crop), "Extraia RENACH e Segurança.", "JSON: {renach, numero_seguranca}")
            if d: dados_iniciais.update(d)
        if not dados_iniciais.get("numero_formulario"):
            crop = img_original.crop((0, 0, int(width * 0.20), height)).rotate(-90, expand=True)
            d = chamar_groq(encode_image_pil(crop), "Leia a sequência numérica.", "JSON: {numero_formulario}")
            if d: dados_iniciais.update(d)

    # === LÓGICA CRLV ===
    if "CRLV" in str(model_class):
        if not dados_iniciais.get("renavam"):
            crop = img_original.crop((0, 0, width, int(height * 0.30)))
            d = chamar_groq(encode_image_pil(crop), "Leia RENAVAM e CRV do topo.", "JSON: {renavam, numero_certificado}")
            if d: dados_iniciais.update(d)
        if not dados_iniciais.get("nome_proprietario"):
            crop = img_original.crop((0, int(height * 0.20), width, int(height * 0.60)))
            d = chamar_groq(encode_image_pil(crop), "Leia NOME e CHASSI do centro.", "JSON: {nome_proprietario, chassi}")
            if d: dados_iniciais.update(d)

    # === LÓGICA ANTT (NOVO!) ===
    if "ANTT" in str(model_class):
        # Se falhar o CNPJ ou Nome, faz Zoom no TOPO
        if not dados_iniciais.get("cpf_cnpj_antt") or not dados_iniciais.get("nome_antt"):
            print("   ...🔍 Zoom no Topo (ANTT CNPJ/Nome)...")
            # Recorta a metade superior (50%) da imagem onde fica o cabeçalho
            crop_topo = img_original.crop((0, 0, width, int(height * 0.50)))
            
            prompt_antt = """
            Analise este CABEÇALHO de ANTT.
            Extraia o NOME DA EMPRESA e o CNPJ/CPF que fica logo abaixo do nome.
            Retorne JSON: {"nome_antt": "...", "cpf_cnpj_antt": "..."}
            """
            d = chamar_groq(encode_image_pil(crop_topo), prompt_antt)
            
            if d:
                if d.get("cpf_cnpj_antt"): dados_iniciais["cpf_cnpj_antt"] = d["cpf_cnpj_antt"]
                if d.get("nome_antt"): dados_iniciais["nome_antt"] = d["nome_antt"]

    try:
        return model_class(**dados_iniciais).model_dump()
    except:
        return dados_iniciais