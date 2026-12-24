#!/usr/bin/env bash
# Mide cuánto gastó Claude en una corrida, sin imprimir secretos ni el contenido de la conversación.
# Uso: bash scripts/medir_consumo.sh <archivo de ejecución de claude-code-action> <etiqueta, ej. generar 2026-12-20-am>
# Imprime una línea JSON con: modelo, turnos, duración, costo equivalente (USD), tokens, herramientas usadas
# (solo cuántas veces cada una) e imágenes leídas. Con SALIDA=<archivo> también la guarda ahí. También la deja en el resumen del job.
set -uo pipefail
F="${1:-}"; E="${2:-}"
[ -s "$F" ] || { echo "Medición: no hay archivo de ejecución (Claude no corrió)"; exit 0; }
M=$(jq -c -s --arg e "$E" '
  (if (.[0] | type) == "array" then .[0] else . end) as $todo
  | ($todo | map(select(.type == "result")) | last) as $r
  | ($todo | map(select(.type == "system" and .subtype == "init")) | first | .model) as $m
  | [ $todo[] | select(.type == "assistant") | .message.content[]? | select(.type == "tool_use") ] as $usos
  | {etiqueta: $e, modelo: $m,
     turnos: $r.num_turns, duracion_s: ((($r.duration_ms // 0) / 1000) | floor),
     costo_usd: $r.total_cost_usd,
     tokens: ($r.usage // {} | {input_tokens, cache_creation_input_tokens, cache_read_input_tokens, output_tokens}),
     por_modelo: ($r.modelUsage // {} | map_values({inputTokens, outputTokens, cacheReadInputTokens, cacheCreationInputTokens, costUSD})),
     herramientas: ($usos | map(.name) | group_by(.) | map({key: .[0], value: length}) | from_entries),
     imagenes_leidas: ([ $usos[] | select(.name == "Read") | (.input.file_path // "") | select(test("\\.(png|jpe?g|webp)$"; "i")) ] | length),
     resultado: $r.subtype, error: $r.is_error}' "$F" 2>/dev/null) || { echo "Medición: no se pudo leer el archivo de ejecución"; exit 0; }
echo "CONSUMO_CLAUDE $M"
[ -n "${SALIDA:-}" ] && echo "$M" > "$SALIDA"  # para la cuenta por tipo de corrida (herramientas/consumo.py del privado)
if [ -n "${GITHUB_STEP_SUMMARY:-}" ]; then
  { echo "### Consumo de Claude"; echo '```json'; echo "$M" | jq .; echo '```'; } >> "$GITHUB_STEP_SUMMARY"
fi
exit 0
