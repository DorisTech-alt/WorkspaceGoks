"""Task-aware runtime tuning for local and online chat models.

Goks keeps its default model settings conservative because it runs on
low-memory laptops. Different requests still benefit from different runtime
settings: a coding fix needs lower randomness, a larger context window and
more tool rounds than a short email, while a long document needs a wider
context and fewer tool rounds. This module classifies the recent conversation
into a small set of task types and returns bounded settings for local Ollama
models and online providers.

The limits are intentionally modest: local context never exceeds 8192 tokens
and online output budgets stay at or below 2048 tokens. Profiles are starting
points only; online callers retry safely without optional tuning fields when
a provider rejects them.
"""
from __future__ import annotations

import re

DEFAULT_TASK = "general"
TOOL_TEMPERATURE_CAP = 0.4
MAX_LOCAL_CONTEXT = 8192
MAX_ONLINE_OUTPUT = 2048

# Lower temperature and a larger context help deterministic code/data work;
# writing keeps more flexibility. Output budgets are capped for low-RAM and
# cost-conscious use.
TASK_PROFILES = {
    "general": {
        "label": "Everyday chat",
        "description": "Balanced replies for questions, explanations and everyday work.",
        "temperature": 0.6,
        "top_p": 0.9,
        "num_ctx": 4096,
        "num_predict": 1024,
        "max_tokens": 1024,
        "keep_messages": 20,
        "max_rounds": 6,
    },
    "coding": {
        "label": "Code and debugging",
        "description": "Lower randomness, wider context and extra tool rounds for code work.",
        "temperature": 0.15,
        "top_p": 0.85,
        "num_ctx": 8192,
        "num_predict": 2048,
        "max_tokens": 2048,
        "keep_messages": 28,
        "max_rounds": 8,
    },
    "data": {
        "label": "Data analysis",
        "description": "Low randomness and wider context for datasets, charts and statistics.",
        "temperature": 0.1,
        "top_p": 0.85,
        "num_ctx": 8192,
        "num_predict": 2048,
        "max_tokens": 2048,
        "keep_messages": 26,
        "max_rounds": 7,
    },
    "reasoning": {
        "label": "Reasoning and maths",
        "description": "Deterministic answers with a moderate context window for multi-step work.",
        "temperature": 0.1,
        "top_p": 0.9,
        "num_ctx": 6144,
        "num_predict": 2048,
        "max_tokens": 2048,
        "keep_messages": 20,
        "max_rounds": 6,
    },
    "research": {
        "label": "Research and current events",
        "description": "Extra tool rounds and a moderate context window for sources and updates.",
        "temperature": 0.25,
        "top_p": 0.9,
        "num_ctx": 6144,
        "num_predict": 1536,
        "max_tokens": 1536,
        "keep_messages": 24,
        "max_rounds": 8,
    },
    "writing": {
        "label": "Writing and rewriting",
        "description": "More flexible phrasing with a compact context window and fewer tool rounds.",
        "temperature": 0.75,
        "top_p": 0.92,
        "num_ctx": 4096,
        "num_predict": 2048,
        "max_tokens": 2048,
        "keep_messages": 16,
        "max_rounds": 4,
    },
    "planning": {
        "label": "Planning and checklists",
        "description": "Structured planning with extra tool rounds and a moderate context window.",
        "temperature": 0.35,
        "top_p": 0.9,
        "num_ctx": 6144,
        "num_predict": 1536,
        "max_tokens": 1536,
        "keep_messages": 24,
        "max_rounds": 8,
    },
    "long_context": {
        "label": "Long-document analysis",
        "description": "Wider context and more retained messages for long documents and transcripts.",
        "temperature": 0.15,
        "top_p": 0.9,
        "num_ctx": 8192,
        "num_predict": 1536,
        "max_tokens": 1536,
        "keep_messages": 32,
        "max_rounds": 5,
    },
}

# Task-specific reply guidance paired with the runtime settings. These are
# prompt-level accuracy and natural-writing reminders, not accuracy guarantees.
TASK_STYLE_GUIDANCE = {
    "general": "Answer directly like a knowledgeable person. Keep it natural and concise; skip filler, restating the question and mechanical bullet lists for simple replies.",
    "coding": "Be exact about file names, commands, versions and error messages. Check the actual files instead of guessing, state assumptions, and explain the fix or trade-off plainly.",
    "data": "Show the key calculation or query logic briefly, double-check numbers, units and rounding, and state any assumptions or missing data instead of inventing values.",
    "reasoning": "Work through the key steps accurately, verify the result before answering, state assumptions, and say clearly when something cannot be determined from the information given.",
    "research": "Separate confirmed facts from claims and speculation, include dates and source links, compare conflicting reports, and say plainly when evidence is missing or weak.",
    "writing": "Write like a person: natural rhythm, varied sentence length, concrete details and a clear point of view. Avoid clichés and AI-sounding filler such as 'delve', 'tapestry', 'in today's fast-paced world', 'it's not just X, it's Y', stacked em dashes and generic wrap-up sentences.",
    "planning": "Make the plan concrete, ordered and realistic. Include owners or dependencies when given, call out risks and keep each step actionable rather than a list of buzzwords.",
    "long_context": "Ground the answer in the provided document, quote or cite the relevant parts, distinguish what the document says from your inference, and point out gaps or contradictions.",
}


def style_guidance(task: str) -> str:
    """Return bounded response guidance for the detected task type."""
    key = task if task in TASK_STYLE_GUIDANCE else DEFAULT_TASK
    return TASK_STYLE_GUIDANCE[key]


# Priority order also breaks exact score ties.
TASK_ORDER = (
    "coding",
    "data",
    "long_context",
    "research",
    "reasoning",
    "writing",
    "planning",
)

LEGACY_PROFILE = {
    "task": None,
    "label": None,
    "description": None,
    "temperature": None,
    "top_p": None,
    "num_ctx": None,
    "num_predict": None,
    "max_tokens": None,
    "keep_messages": None,
    "max_rounds": None,
}

_CODE_EXT = r"\.(?:py|js|jsx|ts|tsx|java|kt|rs|go|cpp|cs|php|rb|swift|dart|html|css|sql|json|ya?ml|sh|ps1)\b"

TASK_PATTERNS = {
    "coding": (
        (re.compile(r"```"), 2.0),
        (re.compile(r"\b(?:code|coding|coder|programming|program|source code)\b"), 1.2),
        (re.compile(r"\b(?:function|method|class|variable|parameter|argument|return value|exception|traceback|stack trace|bug|debug|refactor|compile|runtime error|unit test|pytest|unittest)\b"), 1.4),
        (re.compile(r"\b(?:python|javascript|typescript|java|kotlin|rust|golang|c\+\+|c#|php|ruby|swift|dart|html|css|sql|react|node(?:\.js)?|flask|fastapi|django|express|gradle|bash|powershell|docker|git)\b"), 1.4),
        (re.compile(r"\b[\w-]+" + _CODE_EXT), 1.5),
        (re.compile(r"\b(?:fix|implement|add|update|remove|change|create|build|write|edit|review|debug)\b.{0,35}\b(?:app|application|website|page|component|api|endpoint|function|class|route|database|query|schema|test|script|cli|package|module)\b"), 1.6),
        (re.compile(r"\b(?:api endpoint|pull request|git commit|merge conflict|stack overflow|segmentation fault|null pointer|syntax error|type error)\b"), 1.8),
    ),
    "data": (
        (re.compile(r"\b(?:dataset|data set|dataframe|data frame|csv|excel|spreadsheet|parquet)\b"), 1.8),
        (re.compile(r"\b(?:pandas|numpy|matplotlib|seaborn|scikit-learn|sklearn|jupyter|notebook)\b"), 1.9),
        (re.compile(r"\b(?:data analysis|analy[sz]e (?:the |my )?data|exploratory data|summary statistics|statistical|statistics|regression|correlation|distribution|outlier|hypothesis test|time series|forecast)\b"), 1.6),
        (re.compile(r"\b(?:bar chart|line chart|pie chart|histogram|scatter plot|plot the|visuali[sz]e (?:the )?data)\b"), 1.5),
    ),
    "reasoning": (
        (re.compile(r"\b(?:solve|calculate|compute|derive|prove|proof|theorem|equation|integral|derivative|algebra|geometry|calculus|probability|combinatorics|logarithm|percentage)\b"), 1.5),
        (re.compile(r"\b(?:maths?|mathematics|arithmetic|logic puzzle|riddle|deduce)\b"), 1.6),
        (re.compile(r"\b(?:step-by-step|step by step|reason through|reasoning|explain why|work through|show your work)\b"), 1.2),
        (re.compile(r"\b\d+\s*[+\-*/=^]\s*\d+"), 1.2),
        (re.compile(r"\b(?:optimization|algorithm|complexity|big o)\b"), 1.0),
    ),
    "research": (
        (re.compile(r"\b(?:latest|current|currently|recent|recently|breaking|live)\b"), 0.6),
        (re.compile(r"\b(?:latest|current|today'?s|recent)\s+(?:news|price|value|rate|status|state|situation|version|update|release|weather|score|market|forecast|events?)\b"), 1.8),
        (re.compile(r"\b(?:news|headlines?|weather|market price|stock price|exchange rate|forex|crypto|bitcoin|election|release date|version history|changelog)\b"), 1.6),
        (re.compile(r"\b(?:search (?:the )?(?:web|internet|online)|look up|lookup|research|find sources|cite|sources|references|fact[- ]check|verify if|is it true)\b"), 1.6),
        (re.compile(r"\b(?:compare .* sources|compare sources|official announcement|documentation for)\b"), 1.5),
        (re.compile(r"\b(?:tiktok|reddit|youtube|twitter|instagram|social media)\b.{0,45}\b(?:search|find|trending|top|latest|posts?|videos?|comments?|saying|discussion|reactions?)\b"), 1.9),
        (re.compile(r"\b(?:search|find|check|what(?:'s| is| are)?)\b.{0,45}\b(?:tiktok|reddit|youtube|twitter|instagram|social media)\b"), 1.9),
    ),
    "writing": (
        (re.compile(r"\b(?:write|draft|compose|rewrite|rephrase|paraphrase|edit|polish|proofread)\b.{0,45}\b(?:email|letter|essay|article|post|blog|story|poem|message|caption|bio|resume|cv|cover letter|proposal|report|summary|description|announcement|speech|tweet|thread|newsletter|video script|podcast script)\b"), 2.0),
        (re.compile(r"\b(?:email|letter|essay|blog post|story|poem|caption|slogan|copywriting|cover letter|resume|cv|speech|newsletter|press release)\b"), 1.2),
        (re.compile(r"\b(?:translate|translation|tone|make it (?:sound|more)|shorten|expand|summari[sz]e|summary)\b"), 1.2),
        (re.compile(r"\b(?:create|make|generate|design|draw|write)\b.{0,35}\b(?:image|poster|logo|banner|graphic|illustration|picture|pdf|document|report|flyer|card)\b"), 2.0),
    ),
    "planning": (
        (re.compile(r"\b(?:plan|planning|roadmap|strategy|strategic|timeline|milestone|milestones|checklist|workflow|blueprint|itinerary|schedule|project plan|launch plan|action plan)\b"), 1.6),
        (re.compile(r"\b(?:break (?:this|it) down|step-by-step plan|organi[sz]e|priori[sz]e|estimate|delegate|split (?:the )?work|kickoff)\b"), 1.1),
        (re.compile(r"\b(?:how (?:do|should) (?:i|we) (?:start|approach|structure|organi[sz]e))\b"), 1.2),
    ),
    "long_context": (
        (re.compile(r"\b(?:long document|entire document|whole document|attached (?:file|document)|review this contract|contract|transcript|meeting notes|annual report|research paper|pdf)\b"), 1.8),
        (re.compile(r"\b(?:summari[sz]e (?:this|the|my)|analy[sz]e (?:this|the|my))\b.{0,40}\b(?:document|file|report|contract|transcript|paper|article|text)\b"), 1.8),
    ),
}

CONTINUATION_WORDS = {
    "continue", "go on", "keep going", "yes", "yeah", "ok", "okay", "do it",
    "proceed", "next", "go ahead", "sure", "please continue", "carry on",
}

_CODING_TOOL_NAMES = {"write_file", "edit_file", "run_command"}
_RESEARCH_TOOL_NAMES = {"search_web", "research_current"}


def _clean_text(value) -> str:
    if value is None:
        return ""
    return value if isinstance(value, str) else str(value)


def _content_text(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict):
                for key in ("text", "content"):
                    value = item.get(key)
                    if isinstance(value, str):
                        parts.append(value)
                        break
        return "\n".join(parts)
    return "" if content is None else str(content)


def _task_scores(text: str) -> dict[str, float]:
    lower = _clean_text(text).lower()
    scores = {task: 0.0 for task in TASK_ORDER}
    if not lower:
        return scores
    for task in TASK_ORDER:
        for pattern, weight in TASK_PATTERNS[task]:
            matches = pattern.findall(lower)
            if matches:
                scores[task] += weight + min(len(matches) - 1, 2) * 0.2

    fence_count = lower.count("```")
    if fence_count == 1:
        scores["coding"] += 1.2
    elif fence_count >= 2:
        scores["coding"] += 2.0
    if re.search(r"</?[a-z][a-z0-9-]*(?:\s[^>]*)?>", lower):
        scores["coding"] += 0.6

    length = len(lower)
    if length >= 6000:
        scores["long_context"] += 3.5
    elif length >= 3000:
        scores["long_context"] += 1.5
    elif length >= 1500:
        scores["long_context"] += 0.5

    for attached in re.finditer(r"\[attached file:\s*([^\]\n]+)\]", lower):
        if re.search(r"[\w-]+" + _CODE_EXT, attached.group(1)):
            scores["coding"] += 1.8
        else:
            scores["long_context"] += 2.0
    return scores


def _pick_task(scores: dict[str, float]) -> str:
    best_task, best_score = DEFAULT_TASK, 0.999
    for task in TASK_ORDER:
        score = scores.get(task, 0.0)
        if score > best_score:
            best_task, best_score = task, score
    return best_task


def detect_task(text, has_images: bool = False) -> str:
    """Classify one request into a runtime task profile."""
    del has_images  # Images are described by the vision model before chat detection.
    return _pick_task(_task_scores(_clean_text(text)))


def _looks_like_continuation(text: str) -> bool:
    normalized = re.sub(r"[^a-z ]+", " ", text.lower())
    normalized = " ".join(normalized.split())
    return len(normalized) <= 40 and normalized in CONTINUATION_WORDS


def detect_task_from_messages(messages, has_images: bool = False) -> str:
    """Classify recent conversation history, including tool activity."""
    del has_images
    messages = messages if isinstance(messages, (list, tuple)) else []
    user_texts = []
    for message in messages:
        if not isinstance(message, dict) or message.get("role") != "user":
            continue
        text = _content_text(message.get("content")).strip()
        if text:
            user_texts.append(text)

    scores = {task: 0.0 for task in TASK_ORDER}
    recent = user_texts[-4:]
    continuation = bool(recent) and _looks_like_continuation(recent[-1])
    for index, text in enumerate(reversed(recent)):
        if index == 0:
            weight = 0.1 if continuation else 1.0
        elif index == 1:
            weight = 1.0 if continuation else 0.45
        else:
            weight = 0.4 if continuation else 0.2
        for task, value in _task_scores(text).items():
            scores[task] += value * weight

    for message in messages[-8:]:
        if not isinstance(message, dict):
            continue
        for call in message.get("tool_calls") or []:
            function = call.get("function") if isinstance(call, dict) else None
            name = function.get("name") if isinstance(function, dict) else None
            if name in _CODING_TOOL_NAMES:
                scores["coding"] += 1.2
            elif name in _RESEARCH_TOOL_NAMES:
                scores["research"] += 1.2
            elif name == "run_subagents":
                scores["planning"] += 0.8
        if message.get("role") == "tool" and message.get("tool_name") in _RESEARCH_TOOL_NAMES:
            scores["research"] += 0.5
    return _pick_task(scores)


def profile_for_task(task: str, enabled: bool = True, tools: bool = False) -> dict:
    """Return a copy of the task profile, or legacy defaults when tuning is off."""
    if not enabled:
        return dict(LEGACY_PROFILE)
    key = task if task in TASK_PROFILES else DEFAULT_TASK
    profile = {"task": key, **TASK_PROFILES[key]}
    if tools:
        profile["temperature"] = min(profile["temperature"], TOOL_TEMPERATURE_CAP)
    return profile


def profile_for_text(text, enabled: bool = True, tools: bool = False, has_images: bool = False) -> dict:
    return profile_for_task(detect_task(text, has_images=has_images), enabled=enabled, tools=tools)


def profile_for_messages(messages, enabled: bool = True, tools: bool = False, has_images: bool = False) -> dict:
    return profile_for_task(detect_task_from_messages(messages, has_images=has_images), enabled=enabled, tools=tools)


def _profile_for_source(source, enabled: bool, tools: bool, has_images: bool = False) -> dict:
    if isinstance(source, (list, tuple)):
        return profile_for_messages(source, enabled=enabled, tools=tools, has_images=has_images)
    return profile_for_text(source, enabled=enabled, tools=tools, has_images=has_images)


def _ollama_options(profile: dict, fallback_ctx: int) -> dict:
    fallback = max(512, min(int(fallback_ctx or 4096), MAX_LOCAL_CONTEXT))
    if profile.get("num_ctx") is None:
        return {"num_ctx": fallback}
    return {
        "num_ctx": min(int(profile["num_ctx"]), MAX_LOCAL_CONTEXT),
        "temperature": float(profile["temperature"]),
        "top_p": float(profile["top_p"]),
        "num_predict": int(profile["num_predict"]),
    }


def ollama_options(source, tools: bool = False, enabled: bool = True, fallback_ctx: int = 4096, has_images: bool = False) -> dict:
    """Tuned Ollama options for a text prompt or recent message history."""
    profile = _profile_for_source(source, enabled=enabled, tools=tools, has_images=has_images)
    return _ollama_options(profile, fallback_ctx)


def options_for_task(task: str, tools: bool = False, enabled: bool = True, fallback_ctx: int = 4096) -> dict:
    """Tuned Ollama options for an explicitly known task such as ask_coder."""
    return _ollama_options(profile_for_task(task, enabled=enabled, tools=tools), fallback_ctx)


def online_parameters(source, api_mode: str = "chat_completions", tools: bool = False, enabled: bool = True, has_images: bool = False) -> dict:
    """Tuned provider parameters for a text prompt or recent message history."""
    profile = _profile_for_source(source, enabled=enabled, tools=tools, has_images=has_images)
    if profile.get("max_tokens") is None:
        return {}
    output_budget = min(int(profile["max_tokens"]), MAX_ONLINE_OUTPUT)
    parameters = {
        "temperature": float(profile["temperature"]),
        "top_p": float(profile["top_p"]),
    }
    if api_mode == "responses":
        parameters["max_output_tokens"] = output_budget
    else:
        parameters["max_tokens"] = output_budget
    return parameters
