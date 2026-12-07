import os
from pathlib import Path

# ─── Ollama LLM Configuration ─────────────────────────────────────────────────
OLLAMA_BASE_URL: str = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434/api/generate")
OLLAMA_MODEL: str = os.getenv("OLLAMA_MODEL", "qwen2.5:0.5b")
OLLAMA_TEMPERATURE: float = float(os.getenv("OLLAMA_TEMPERATURE", "0.2"))
# Synthesis prompts (argument_map, research_tree) are very long — give Ollama plenty of time.
# This controls the READ timeout only; connect timeout is always 10s.
OLLAMA_TIMEOUT: int = int(os.getenv("OLLAMA_TIMEOUT", "180"))

# ─── Retrieval Configuration ───────────────────────────────────────────────────
OPENALEX_BASE_URL: str = "https://api.openalex.org/works"
SEMANTIC_SCHOLAR_BASE_URL: str = "https://api.semanticscholar.org/graph/v1/paper/"

DEFAULT_TOP_K: int = 3
DEFAULT_YEAR_FROM: int = 2023
RETRIEVAL_CANDIDATE_MULTIPLIER: float = 1.0   # Keep tight — no over-fetching
HTTP_TIMEOUT: int = 10
MAX_CONCURRENT_ENRICHMENTS: int = int(os.getenv("MAX_CONCURRENT_ENRICHMENTS", "10"))  # asyncio.gather concurrency cap

# ─── Embedding Configuration ──────────────────────────────────────────────────
# all-MiniLM-L6-v2: 384-dim, 22M params, ~50ms/sentence on CPU — best speed/quality tradeoff
EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
EMBEDDING_DIM: int = 384
# Number of texts sent to the model in a single forward pass.
# Larger = faster throughput; smaller = lower peak memory.
EMBEDDING_BATCH_SIZE: int = int(os.getenv("EMBEDDING_BATCH_SIZE", "64"))

# Persistent storage for FAISS index and embedding cache
DATA_DIR: Path = Path(__file__).parent.parent / "data"
FAISS_INDEX_PATH: Path = DATA_DIR / "faiss_index.bin"
EMBEDDING_CACHE_PATH: Path = DATA_DIR / "embedding_cache.pkl"
VECTOR_METADATA_PATH: Path = DATA_DIR / "vector_metadata.pkl"

# ─── Hybrid Ranking Weights ────────────────────────────────────────────────────
# Must sum to 1.0. Recency and citation weights are split proportionally when
# citation data is unavailable.
WEIGHT_SEMANTIC: float = float(os.getenv("WEIGHT_SEMANTIC", "0.6"))
WEIGHT_RECENCY: float = float(os.getenv("WEIGHT_RECENCY", "0.2"))
WEIGHT_CITATION: float = float(os.getenv("WEIGHT_CITATION", "0.2"))

# Papers older than this many years from today score 0 on recency
RECENCY_DECAY_YEARS: int = int(os.getenv("RECENCY_DECAY_YEARS", "10"))
CURRENT_YEAR: int = 2026   # Updated at deploy time; used for recency normalisation

# ─── API Response Cache ───────────────────────────────────────────────────────
# In-process TTL cache keyed by (query, mode, year_from, min_citations, top_k).
# Set to 0 to disable caching entirely.
API_CACHE_TTL_SECONDS: int = int(os.getenv("API_CACHE_TTL_SECONDS", "900"))  # 15 min default

# ─── Logging ──────────────────────────────────────────────────────────────────
# LOG_FORMAT: 'json' for structured production logs, 'text' for human-readable dev logs
LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
LOG_FORMAT: str = os.getenv("LOG_FORMAT", "text")   # 'json' | 'text'

# ─── API Configuration ────────────────────────────────────────────────────────
CORS_ORIGINS: list[str] = [
    os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")
]
