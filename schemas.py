from pydantic import BaseModel, Field, field_validator
from typing import Optional
import re

# --- Função Auxiliar de Limpeza ---
def clean_digits(v):
    if v:
        return re.sub(r'\D', '', v) # Remove tudo que não é número
    return v

# --- 1. CNH COMPLETA (Versão Consolidada) ---
class CNHSchema(BaseModel):
    # Dados Pessoais
    nome_motorista: Optional[str] = Field(None, description="Nome completo do motorista")
    cpf: str = Field(..., description="CPF do motorista (apenas números)")
    data_nascimento: Optional[str] = Field(None, description="Data de Nascimento (DD/MM/AAAA)")
    
    # Filiação (Melhoria aplicada aqui)
    nome_mae: Optional[str] = Field(None, description="Nome da mãe. Se houver filiação afetiva, priorize a mãe biológica.")
    nome_pai: Optional[str] = Field(None, description="Nome do pai (se houver na filiação).")

    # Dados da Habilitação
    numero_registro: Optional[str] = Field(None, description="Nº de Registro da CNH (geralmente em vermelho, abaixo do CPF)")
    validade: Optional[str] = Field(None, description="Data de Validade")
    data_emissao: Optional[str] = Field(None, description="Data de Emissão da CNH")
    primeira_habilitacao: Optional[str] = Field(None, description="Data da 1ª Habilitação")
    categoria: Optional[str] = Field(None, description="Categoria da Habilitação (A, B, AB, etc)")
    cidade_emissao: Optional[str] = Field(None, description="Local/Cidade de emissão")

    # Campos "Difíceis" (Com descrições reforçadas para a IA)
    numero_formulario: Optional[str] = Field(None, description="Número do Formulário/Espelho. Procure por uma sequência numérica na VERTICAL (deitada) na lateral esquerda da foto.")
    
    renach: Optional[str] = Field(None, description="Código RENACH. Localizado no RODAPÉ DIREITO (canto inferior), abaixo da assinatura do emissor. Geralmente começa com a sigla do estado (Ex: SP000...).")
    
    numero_seguranca: Optional[str] = Field(None, description="Número de Segurança. Numeração longa localizada no canto inferior direito ou verso.")

    # Validador Obrigatório (Não esqueça disso!)
    @field_validator('cpf')
    @classmethod
    def validar_cpf(cls, v):
        return clean_digits(v)

# --- 2. COMPROVANTE DE ENDEREÇO (Universal) ---
class EnderecoSchema(BaseModel):
    # Foco total em achar ONDE a pessoa mora, ignorando a empresa.
    
    cep: str = Field(..., description="CEP do CLIENTE/DESTINATÁRIO. Geralmente próximo ao nome do titular. NÃO pegue o CEP da empresa emissora no rodapé.")
    
    logradouro: Optional[str] = Field(None, description="Endereço de Instalação ou Cobrança (Rua, Av, Número). Busque pelo bloco de endereço do CLIENTE.")
    
    cidade: Optional[str] = Field(None, description="Cidade do cliente.")
    uf: Optional[str] = Field(None, description="Estado (UF) do cliente.")
    
    # Campos Extras para validar a veracidade
    nome_titular: Optional[str] = Field(None, description="Nome completo do consumidor/cliente que aparece no cabeçalho da fatura.")
    
    data_emissao: Optional[str] = Field(None, description="Data de emissão, Vencimento ou Leitura. Formato DD/MM/AAAA. Usado para validar se a conta é recente.")
    
    tipo_documento: Optional[str] = Field(None, description="Qual é este documento? Ex: 'Conta de Luz', 'Fatura Cartão', 'Conta de Água'.")

    @field_validator('cep')
    @classmethod
    def validar_cep(cls, v):
        # Remove traços e pontos, deixando só números
        return clean_digits(v)

# --- 3. CRLV (Veículo) - Versão Tunada ---
class CRLVSchema(BaseModel):
    # Identificação Principal
    placa: str = Field(..., description="Placa do veículo (Letras e Números).")
    renavam: Optional[str] = Field(None, description="Código RENAVAM. Localizado no TOPO ESQUERDO, label 'COD. RENAVAM'. NÃO confunda com números de IPVA ou Cota Única no rodapé.")
    numero_certificado: Optional[str] = Field(None, description="Número do CRV/Certificado (Nº). Localizado no CANTO SUPERIOR DIREITO, acima do exercício.")
    
    # Identificação do Veículo
    chassi: Optional[str] = Field(None, description="Número do Chassi (17 caracteres). Geralmente no meio do documento, lado direito.")
    ano_fabricacao: Optional[str] = Field(None, description="Ano de Fabricação (Fab)")
    ano_modelo: Optional[str] = Field(None, description="Ano do Modelo (Mod)")
    modelo: Optional[str] = Field(None, description="Marca/Modelo do veículo")
    cor: Optional[str] = Field(None, description="Cor predominante")
    
    # Proprietário
    nome_proprietario: Optional[str] = Field(None, description="Nome completo do proprietário. Localizado no bloco central.")
    cpf_cnpj_proprietario: Optional[str] = Field(None, description="CPF ou CNPJ do proprietário.")
    
    # Outros
    exercicio: Optional[str] = Field(None, description="Ano de Exercício do documento (Ex: 2023, 2024)")
    cidade_emplacado: Optional[str] = Field(None, description="Cidade/UF de emplacamento (Local)")

    @field_validator('placa')
    @classmethod
    def clean_placa(cls, v):
        if v:
            return v.replace("-", "").strip().upper()
        return v
    
    @field_validator('renavam')
    @classmethod
    def clean_renavam(cls, v):
        # Remove traços e garante que não pegou lixo
        if v:
            return re.sub(r'\D', '', v)
        return v
# --- 4. ANTT (Atualizado) ---
class ANTTSchema(BaseModel):
    rntrc: str = Field(..., description="Número do RNTRC (Registro ANTT). Geralmente em destaque ou no campo RNTRC.")
    
    # MELHORIA AQUI: Descrição muito mais específica
    cpf_cnpj_antt: Optional[str] = Field(None, description="CPF ou CNPJ da empresa/transportador. Localizado no BLOCO SUPERIOR, logo abaixo do Nome da Empresa. Procure pelo rótulo 'CNPJ:' ou 'CPF:'.")
    
    nome_antt: Optional[str] = Field(None, description="Nome do transportador ou Razão Social. Localizado no topo.")
    validade: Optional[str] = Field(None, description="Data de validade do certificado (Valido ate).")

    @field_validator('rntrc')
    @classmethod
    def clean_rntrc(cls, v):
        return clean_digits(v)
    
    @field_validator('cpf_cnpj_antt')
    @classmethod
    def clean_doc(cls, v):
        return clean_digits(v)