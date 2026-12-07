# Lokale KI – NVIDIA RTX 2080 Ti (11 GB)

Siehe auch `docs/rtx-2080-ti-presets.md` und `GET /api/presets/rtx-2080-ti`.

## Grundsatz

Ein **geteiltes Modell** im VRAM. Mitarbeiter unterscheiden sich über Systemprompts, Speicher und Rechte – nicht über parallele Vollmodelle.

## Empfehlungen

- Ollama: `llama3.1:8b-instruct-q4_K_M`, alternativ `qwen2.5-coder:7b-instruct-q4_K_M`
- LM Studio: entsprechende Q4_K_M-GGUFs, Server `http://127.0.0.1:1234/v1`
- Kontext 4k–8k, `max_parallel_requests=1`

## Einrichten in der App

1. Provider „Ollama“ oder „LM Studio“ anlegen
2. Verbindung testen
3. Mitarbeitern dasselbe Modell zuweisen, Prompts individualisieren
