# 📊 Análise Automatizada de FIIs 🏢

Um conjunto de ferramentas Python para análise inteligente de Fundos de Investimento Imobiliário (FIIs) brasileiros.

## ✨ Funcionalidades

- 🔍 **Coleta Automática de Dados**: Busca cotações e dividendos via Yahoo Finance
- 💰 **Análise de Dividendos**: Cálculo automatizado de retornos
- 🤖 **Filtragem Inteligente**: Remove FIIs em processo de desinvestimento/liquidação
- 📈 **Top 10 FIIs**: Ranking automático baseado em critérios configuráveis
- 🔄 **Atualização Constante**: Mantém dados sempre atualizados
- 🎯 **Busca Inteligente**: Verifica fatos relevantes em fontes confiáveis

## 🚀 Como Usar

1. Clone o repositório
2. Instale as dependências:
```bash
pip install -r requirements.txt
```
3. Configure o arquivo `.env` com suas credenciais (caso use LLM)
4. Execute a coleta de dados:
```bash
python ConseguirCotacoesFIIS.py
```
5. Execute a análise:
```bash
python AnalisarOfertas.py
```

## 📝 Configuração

Ajuste as configurações no topo do arquivo `AnalisarOfertas.py`:
- `DATA_MIN`: Data mínima para considerar dividendos
- `SLEEP_BETWEEN_QUERIES`: Intervalo entre buscas
- `USE_LLM`: Ativar/desativar análise via LLM (opcional)

## 📊 Saída

O programa gera:
- `resultados_fiis.csv`: Dados brutos coletados
- `resultados_fiis_top10.csv`: Top 10 FIIs após análise
- `resultados_fiis_analysis.json`: Relatório detalhado da análise

## 🛠️ Tecnologias

- Python 3.9+
- pandas
- yfinance
- DDGS (DuckDuckGo Search)
- Groq LLM (opcional)

## ⚠️ Aviso Legal

Este é um projeto educacional/pesquisa. Não tome decisões de investimento baseadas apenas nesta ferramenta. Sempre faça sua própria análise e consulte profissionais qualificados.
