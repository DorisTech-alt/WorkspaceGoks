"""Human-friendly starter catalogue for one-click Ollama model setup.

Model identifiers stay in code; users choose by job, size and hardware guidance.
RAM guidance is deliberately conservative and is not a performance guarantee.
"""
from __future__ import annotations

MODEL_PRESETS = (
    {
        "id": "gemma3:1b", "title": "Everyday assistant", "category": "general",
        "summary": "A compact model for everyday questions, summaries and rewriting.",
        "size_bytes": 806 * 1024**2, "min_free_ram_bytes": 3 * 1024**3,
        "context": "32K", "capabilities": ["Chat", "Summaries"],
        "strength": "Small download", "url": "https://ollama.com/library/gemma3",
    },
    {
        "id": "qwen2.5-coder:1.5b", "title": "Coding helper", "category": "coding",
        "summary": "A small code-focused model for explanations, snippets and focused fixes.",
        "size_bytes": 986 * 1024**2, "min_free_ram_bytes": 4 * 1024**3,
        "context": "32K", "capabilities": ["Code", "Debugging"],
        "strength": "Best small coding pick", "url": "https://ollama.com/library/qwen2.5-coder",
    },
    {
        "id": "deepseek-r1:1.5b", "title": "Reasoning starter", "category": "reasoning",
        "summary": "A compact reasoning model for step-by-step questions and maths.",
        "size_bytes": int(1.1 * 1024**3), "min_free_ram_bytes": 4 * 1024**3,
        "context": "128K", "capabilities": ["Reasoning", "Maths"],
        "strength": "Reasoning-focused", "url": "https://ollama.com/library/deepseek-r1",
    },
    {
        "id": "qwen3.5:0.8b", "title": "Small multimodal assistant", "category": "general",
        "summary": "A small model family with text, image and tool capabilities.",
        "size_bytes": int(1.3 * 1024**3), "min_free_ram_bytes": 5 * 1024**3,
        "context": "256K", "capabilities": ["Chat", "Images", "Tools"],
        "strength": "Small multimodal option", "url": "https://ollama.com/library/qwen3.5",
    },
    {
        "id": "gemma3:4b", "title": "Image understanding", "category": "vision",
        "summary": "A vision-capable model for questions about images and screenshots.",
        "size_bytes": int(3.4 * 1024**3), "min_free_ram_bytes": 8 * 1024**3,
        "context": "128K", "capabilities": ["Chat", "Image input"],
        "strength": "Vision capable", "url": "https://ollama.com/library/gemma3",
    },
    {
        "id": "qwen2.5-coder:7b", "title": "Stronger coding model", "category": "coding",
        "summary": "A larger coding model for more involved generation and debugging.",
        "size_bytes": int(4.7 * 1024**3), "min_free_ram_bytes": 12 * 1024**3,
        "context": "32K", "capabilities": ["Code", "Debugging"],
        "strength": "Higher capacity; needs more memory", "url": "https://ollama.com/library/qwen2.5-coder",
    },
)


def recommendations(hardware: dict, installed: list[str] | None = None) -> dict:
    """Annotate curated models with current local RAM and disk availability."""
    ram = max(0, int(hardware.get("ram_available", 0) or 0))
    disk = max(0, int(hardware.get("disk_free", 0) or 0))
    installed_names = {str(name) for name in (installed or [])}
    result = []
    for preset in MODEL_PRESETS:
        item = dict(preset)
        disk_need = int(preset["size_bytes"] * 1.15)
        ram_ok = ram >= preset["min_free_ram_bytes"]
        disk_ok = disk >= disk_need
        item.update({
            "installed": preset["id"] in installed_names,
            "ram_ok": ram_ok,
            "disk_ok": disk_ok,
            "recommended": ram_ok and disk_ok,
            "estimated_disk_needed": disk_need,
            "ram_guidance": "Fits the current free-RAM estimate" if ram_ok else "May run slowly or fail with current free RAM",
            "disk_guidance": "Enough free disk space" if disk_ok else "Not enough free disk space for this download estimate",
        })
        result.append(item)
    return {
        "hardware": {
            "ram_available": ram,
            "ram_total": int(hardware.get("ram_total", 0) or 0),
            "disk_free": disk,
        },
        "models": result,
        "note": "RAM and disk guidance is approximate. Actual memory use depends on Ollama, context length, other applications and model settings. Downloads start only after you press Download.",
    }
