# analise_fiis_sem_estourar_tokens.py
import os, re, time, json, unicodedata
import pandas as pd
import numpy as np
from ddgs import DDGS  # busca grátis DuckDuckGo
from dotenv import load_dotenv

# ============ CONFIG ============
CSV_PATH = "resultados_fiis.csv"
OUTPUT_TOP10_CSV = "resultados_fiis_top10.csv"
OUTPUT_JSON = "resultados_fiis_analysis.json"
DATA_MIN = "2025-05-01"
SLEEP_BETWEEN_QUERIES = 0.6      # para ser gentil com a busca
MAX_RESULTS_PER_SEARCH = 6
USE_LLM = False                   # True para revisão opcional via LLM em poucos casos
LLM_TOP_N_PER_CALL = 12           # mini-lote caso USE_LLM=True
# ================================

load_dotenv()

# --------- util ---------
def norm_text(s: str) -> str:
    if not isinstance(s, str): s = str(s or "")
    s = "".join(ch for ch in unicodedata.normalize("NFKD", s) if not unicodedata.combining(ch))
    return s.lower()

KEYWORDS = [
    "desinvestimento", "liquidação", "liquidacao", "encerramento",
    "amortização total", "amortizacao total", "extinção", "extincao",
    "conclusão do desinvestimento", "dissolução", "dissolucao"
]

def has_kill_keywords(text: str) -> bool:
    t = norm_text(text)
    return any(k in t for k in KEYWORDS)

def ddg_search_fii(ticker: str, extra_terms: str = "") -> list[dict]:
    q = f"site:fiis.com.br {ticker} fatos relevantes {extra_terms}".strip()
    items = []
    with DDGS() as ddgs:
        for r in ddgs.text(q, max_results=MAX_RESULTS_PER_SEARCH):
            items.append({
                "title": r.get("title") or "",
                "url": r.get("href") or "",
                "snippet": r.get("body") or ""
            })
    return items

# --------- carrega dados ---------
df = pd.read_csv(CSV_PATH, sep=";", encoding="utf-8")
df.columns = df.columns.str.strip().str.replace("\ufeff","")
if "DataUltimoDividendo" in df.columns:
    df["DataUltimoDividendo"] = pd.to_datetime(df["DataUltimoDividendo"], errors="coerce")

for c in ["UltimaCotacao","UltimoDividendo"]:
    if c in df.columns:
        df[c] = pd.to_numeric(df[c], errors="coerce")

if "Erro" in df.columns:
    df = df.drop(columns=["Erro"])

# filtros mínimos
if "DataUltimoDividendo" in df.columns:
    df = df[(~df["DataUltimoDividendo"].isna()) & (df["DataUltimoDividendo"] >= DATA_MIN)]
df = df[~df["UltimaCotacao"].isna()]

if "QtdeCotas" not in df.columns:
    df["QtdeCotas"] = (300 / df["UltimaCotacao"].replace(0, np.nan)).fillna(0).astype(int)
if "Dividendos" not in df.columns:
    df["Dividendos"] = pd.to_numeric(df["QtdeCotas"] * df["UltimoDividendo"], errors="coerce").fillna(0)

if "Fundo" not in df.columns:
    raise ValueError("CSV precisa ter coluna 'Fundo' (ticker).")

df["Fundo"] = df["Fundo"].astype(str).str.upper().str.strip()
df = df.sort_values(by=["Dividendos","DataUltimoDividendo"], ascending=[False, False]).reset_index(drop=True)

COLUMNS_KEEP = ["Fundo","UltimaCotacao","UltimoDividendo","QtdeCotas","Dividendos","DataUltimoDividendo"]
df_view = df[[c for c in COLUMNS_KEEP if c in df.columns]].copy()

# --------- varredura web sem LLM ---------
excluir = set()
notas = {}

print(f"Tickers para checagem: {len(df_view)}")
for i, row in df_view.iterrows():
    ticker = row["Fundo"]
    try:
        results = ddg_search_fii(ticker, extra_terms="desinvestimento liquidação encerramento amortização total")
        # heurística: se qualquer resultado do fiis.com.br contiver palavras-chave em título/snippet/url -> marcar exclusão
        evidencias = []
        for it in results:
            blob = " ".join([it["title"], it["snippet"], it["url"]])
            if has_kill_keywords(blob):
                evidencias.append({"title": it["title"], "url": it["url"]})
        if evidencias:
            excluir.add(ticker)
            notas[ticker] = f"Evidências de desinvestimento/liquidação/encerramento (ex.: {evidencias[0]['title']})"
        else:
            # opcional: segunda busca “fatos relevantes” puro
            results2 = ddg_search_fii(ticker, extra_terms="")
            for it in results2:
                blob = " ".join([it["title"], it["snippet"], it["url"]])
                if has_kill_keywords(blob):
                    excluir.add(ticker)
                    notas[ticker] = f"Evidências em fatos relevantes (ex.: {it['title']})"
                    break
        # pausa educada
        time.sleep(SLEEP_BETWEEN_QUERIES)
    except Exception as e:
        notas[f"{ticker}_warn"] = f"Falha na busca: {e}"

print(f"Excluídos por heurística: {len(excluir)} -> {sorted(list(excluir))[:12]}{'...' if len(excluir)>12 else ''}")

# --------- revisão opcional via LLM (mini-lotes) ---------
if USE_LLM:
    from groq import Groq
    client = Groq(api_key=os.getenv("GROQ_API_KEY"))
    # candidatos “ambíguos” = quem NÃO foi excluído mas você quer uma segunda opinião
    kept = df_view[~df_view["Fundo"].isin(excluir)].copy()
    tickers = kept["Fundo"].tolist()

    def chunk(lst, n):
        for i in range(0, len(lst), n):
            yield lst[i:i+n]

    SYSTEM = {
        "role":"system",
        "content":(
            "Você é um analista de FIIs. Receberá uma lista de tickers e alguns títulos/snippets de busca. "
            "Retorne ESTRITAMENTE JSON: {\"exclude\":[\"TICKER1\"...], \"notes\":{...}}. "
            "Exclua somente se houver forte evidência de desinvestimento/liquidação/encerramento/amortização total. "
            "Se não tiver certeza, não exclua."
        )
    }

    def ask_llm(tickers_batch):
        # mini contexto: só os tickers, e NENHUM dataframe grande
        user = {"role":"user","content":json.dumps({"tickers": tickers_batch}, ensure_ascii=False)}
        resp = client.chat.completions.create(
            model="meta-llama/llama-4-maverick-17b-128e-instruct",
            messages=[SYSTEM, user],
            temperature=0.1,
        )
        content = resp.choices[0].message.content.strip()
        try:
            data = json.loads(content)
            excl = [str(x).upper().strip() for x in (data.get("exclude",[]) or [])]
            notes = data.get("notes",{}) or {}
            return excl, notes
        except Exception:
            return [], {"_warning_llm":"Resposta não-JSON"}

    for batch in chunk(tickers, LLM_TOP_N_PER_CALL):
        excl2, notes2 = ask_llm(batch)
        for t in excl2:
            excluir.add(t)
        notas.update(notes2)
        time.sleep(0.3)

# --------- Top 10 após exclusões ---------
mask_keep = ~df["Fundo"].isin(excluir)
df_final = df.loc[mask_keep, COLUMNS_KEEP].copy()
df_final = df_final.sort_values(by=["Dividendos","DataUltimoDividendo"], ascending=[False, False]).head(10)
df_final.to_csv(OUTPUT_TOP10_CSV, sep=";", index=False, encoding="utf-8")

saida = {
    "params": {
        "data_min": DATA_MIN,
        "sleep_between_queries": SLEEP_BETWEEN_QUERIES,
        "max_results_per_search": MAX_RESULTS_PER_SEARCH,
        "use_llm": USE_LLM
    },
    "excluidos": sorted(list(excluir)),
    "notes": notas,
    "top10_preview": df_final.to_dict(orient="records")
}
with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
    json.dump(saida, f, ensure_ascii=False, indent=2, default=str)

print("\n=== TOP 10 FINAL ===")
print(df_final.to_string(index=False))
print(f"\nArquivos gerados:\n- {OUTPUT_TOP10_CSV}\n- {OUTPUT_JSON}")
