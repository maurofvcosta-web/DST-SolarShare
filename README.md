# SolarShare Advanced — mapa OpenStreetMap sem API Key

Esta versão usa OpenStreetMap com Leaflet e não necessita de API Key, conta Google ou faturação.

## Mapa

1. Abra **Ativos e mapa**.
2. Selecione cada membro e introduza latitude/longitude.
3. Clique em **Guardar ativos e localização**.
4. Escolha **Mostrar membros** ou **Mostrar membros e fluxos**.
5. Clique em **Atualizar mapa**.

Os fluxos só ficam disponíveis depois de calcular uma simulação.

O mapa não exige API, mas necessita de Internet para carregar os mosaicos do OpenStreetMap e a biblioteca Leaflet. Se o Qt WebEngine não estiver disponível, a aplicação apresenta o mapa técnico integrado como fallback.

## Execução

```cmd
py -m pip install -r requirements.txt
py main.py
```

## Correção do mapa de fluxos
A camada de fluxos aceita agora os nomes de colunas produzidos pelo motor modular (`Origem`, `Destino`, `Energia kWh`). As ligações são desenhadas com espessura proporcional à energia e seta de direção. É necessário calcular uma simulação e selecionar `Mostrar membros e fluxos`.

## Tema visual
Esta edição utiliza exclusivamente o tema escuro SolarShare/dstsolar. A alternância para tema claro foi removida. Os gráficos e o mapa integrado também usam fundos escuros.
