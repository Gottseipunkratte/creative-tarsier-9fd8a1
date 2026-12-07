"""Empfehlungen und Presets für lokale Modelle auf NVIDIA RTX 2080 Ti (11 GB VRAM).

Ein geteiltes Modell reicht – Mitarbeiter unterscheiden sich über Systemprompts/Kontexte.
"""

from __future__ import annotations

RTX_2080_TI_PRESETS = {
    "gpu": {
        "name": "NVIDIA GeForce RTX 2080 Ti",
        "vram_gb": 11,
        "notes": [
            "Ein geteiltes Modell im VRAM, getrennte Prompts/Kontexte pro Mitarbeiter",
            "Quantisierung Q4_K_M / Q5_K_M bevorzugen",
            "Kontext 4k–8k je nach freiem VRAM",
        ],
    },
    "ollama": {
        "recommended_models": [
            {
                "name": "llama3.1:8b-instruct-q4_K_M",
                "approx_vram_gb": 6.5,
                "role": "Allzweck / stark empfohlen",
            },
            {
                "name": "qwen2.5-coder:7b-instruct-q4_K_M",
                "approx_vram_gb": 6.0,
                "role": "Code / IT",
            },
            {
                "name": "mistral:7b-instruct-q4_0",
                "approx_vram_gb": 5.0,
                "role": "Leicht / parallelitätsfreundlich",
            },
        ],
        "modelfile_hints": {
            "num_ctx": 4096,
            "num_gpu": 99,
            "temperature": 0.4,
        },
        "pull_commands": [
            "ollama pull llama3.1:8b-instruct-q4_K_M",
            "ollama pull qwen2.5-coder:7b-instruct-q4_K_M",
        ],
    },
    "lm_studio": {
        "recommended_gguf": [
            "Llama-3.1-8B-Instruct-Q4_K_M.gguf",
            "Qwen2.5-Coder-7B-Instruct-Q4_K_M.gguf",
        ],
        "server": {
            "base_url": "http://127.0.0.1:1234/v1",
            "gpu_offload": "max",
            "context_length": 4096,
            "n_gpu_layers": -1,
        },
    },
    "runtime_defaults": {
        "max_parallel_requests": 1,
        "daily_token_limit": 250_000,
        "shared_model": True,
        "comment": "Bei 11 GB VRAM Parallelität niedrig halten; Queue übernimmt Lastverteilung",
    },
}