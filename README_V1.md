# SolarShare v1.0 — Protótipo profissional modular

Inclui gestão de projetos CER e documentos, simulação energética, membros BT/MT,
fluxos, mapa OpenStreetMap, cenários, otimização, dicas, consultor por regras,
histórico retomável, relatórios, pré-dimensionamento FV/bateria/potência contratada
e análise financeira (cash-flow, VAL e payback).

## Limites

- O dimensionamento é de pré-estudo e deve ser validado por engenharia.
- O consultor é baseado em regras; não envia dados para serviços externos.
- Monitorização E-REDES/SCADA/inversores requer conectores e credenciais reais.
- Os caminhos de documentos são guardados; os ficheiros não são copiados.

## Execução

```cmd
py -m pip install -r requirements.txt
py main.py
```

## Interface moderna v1.1

A interface recebeu um redesign visual completo:

- navegação lateral mais larga, com ícones e hierarquia clara;
- cartões KPI com maior contraste e espaçamento;
- botões, campos, tabelas e barras de progresso com cantos arredondados;
- sombras suaves nos cartões;
- tema claro e tema escuro, alternáveis no canto superior direito;
- cabeçalho fixo com estado da aplicação em formato de etiqueta;
- tabelas mais limpas, sem grelha visual pesada;
- tipografia Segoe UI Variable/Segoe UI e paleta DST Solar.

O motor de cálculo e a persistência não foram alterados por este redesign.
