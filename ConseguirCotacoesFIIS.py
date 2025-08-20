import pandas as pd
import yfinance as yf

# Lê a lista de FIIs (coluna 'Fundo' = ticker, ex: HGLG11.SA)
lista = pd.read_csv("fundosListados.csv", sep=";", encoding="latin1")
lista["codigo"] = lista["Fundo"] + "11.SA"  # Adiciona o sufixo .SA para Yahoo Finance
lista["codigo"] = lista["codigo"].str.replace(r"\$", "", regex=True)


resultados = []

for ticker in lista['codigo'].astype(str).str.strip():
    registro = {
        "Ticker": ticker,
        "UltimaCotacao": None,
        "DataCotacao": None,
        "UltimoDividendo": None,
        "DataUltimoDividendo": None,
        "Erro": None
    }

    try:
        fii = yf.Ticker(ticker)

        # Última cotação
        hist = fii.history(period="1d", auto_adjust=False)
        if not hist.empty:
            registro["UltimaCotacao"] = float(hist["Close"].iloc[-1])
            registro["DataCotacao"] = hist.index[-1].date().isoformat()

        # Último dividendo
        dividendos = fii.dividends
        if dividendos is not None and not dividendos.empty:
            registro["UltimoDividendo"] = float(dividendos.iloc[-1])
            registro["DataUltimoDividendo"] = dividendos.index[-1].date().isoformat()

        # (Opcional) log no console
        print(f"Ticker {ticker}: cotação={registro['UltimaCotacao']} | último dividendo={registro['UltimoDividendo']}")

    except Exception as e:
        registro["Erro"] = str(e)
        print(f"Erro ao processar {ticker}: {e}")

    resultados.append(registro)

# Salva em CSV (usando ; para abrir bem no Excel/PT-BR)
df = pd.DataFrame(resultados)
df.to_csv("resultados_fiis.csv", index=False, sep=";", encoding="utf-8")

print("Arquivo salvo: resultados_fiis.csv")
