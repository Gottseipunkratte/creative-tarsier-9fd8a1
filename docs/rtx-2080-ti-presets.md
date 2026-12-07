# Lokale Modelle – RTX 2080 Ti (11 GB VRAM)

Empfehlung: **ein geteiltes Modell** im VRAM, Mitarbeiter über Systemprompts/Kontexte unterscheiden.

## Ollama

```bash
ollama pull llama3.1:8b-instruct-q4_K_M
ollama pull qwen2.5-coder:7b-instruct-q4_K_M
```

Hints: `num_ctx=4096`, `temperature≈0.4`, Parallelität 1.

## LM Studio

- GGUF: `Llama-3.1-8B-Instruct-Q4_K_M.gguf` oder `Qwen2.5-Coder-7B-Instruct-Q4_K_M.gguf`
- Server: `http://127.0.0.1:1234/v1`, GPU offload max, Kontext 4k

## Runtime

API: `GET /api/presets/rtx-2080-ti` liefert dieselben Presets maschinenlesbar.
`max_parallel_requests=1`, Tages-Tokenlimit konservativ (~250k).
