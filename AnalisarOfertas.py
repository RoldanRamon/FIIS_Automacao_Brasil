import pandas as pd
import numpy as np
import dotenv
import os
from groq import Groq
import json

dotenv.load_dotenv()
api_key = os.getenv('GROQ_API_KEY')

df = pd.read_csv("resultados_fiis.csv", sep=";", encoding="utf-8")
df['DataUltimoDividendo'] = pd.to_datetime(df['DataUltimoDividendo'], errors='coerce')
df = df[(~df['DataUltimoDividendo'].isna()) & (df['DataUltimoDividendo'] >= '2025-05-01') & (~df['UltimaCotacao'].isna())]
df = df.drop(columns=['Erro'])
df['QtdeCotas'] = (300 / df['UltimaCotacao'].replace(0, np.nan)).fillna(0).astype(int)


df['Dividendos'] = df['QtdeCotas'] * df['UltimoDividendo']
df['Dividendos'] = pd.to_numeric(df['Dividendos'], errors='coerce')
df = df.sort_values(by=['Dividendos','DataUltimoDividendo'], ascending=[False, False])

print(df.head())

client = Groq(
    api_key=os.environ.get("GROQ_API_KEY"),
)

chat_completion = client.chat.completions.create(
    messages=[
        {
            "role": "system",
            "content": """Você é um especialista em análise de Fundos de Investimento Imobiliário (FIIs)
            e deve analisar os dados fornecidos para identificar os melhores investimentos com base na estrategia de evitar papeis com 'desinvestimento e liquidação' e depois disso buscar com dividendos mais atrativos.""",
        },
        {
            "role": "user",
            "content": f"""analise os FIIs {df} e tabele os melhores 10 considerando que o investimento maximo é de 300 reais.
            Pesquise na internet dentro do site https://fiis.com.br/ sobre os fatos relevantes e desconsidere da lista os FIIs que estão em desinvestimento e liquidação (cairam >= 50%).
            Explique o porquê de cada um ser uma boa escolha.""",
        }
    ],
    model="meta-llama/llama-4-maverick-17b-128e-instruct",
)
response = chat_completion.choices[0].message.content

with open('resultados_fiis.json', 'w', encoding='utf-8') as f:
    json.dump({"analysis": response}, f, ensure_ascii=False, indent=4)
    
print(response)