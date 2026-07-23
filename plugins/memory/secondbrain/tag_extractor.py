"""B 类模块：Tag 自动提取。

DOMAIN_TAGS 词典命中 → 规则直达（known_tags）。
未命中词 → unknown_terms → 进 LLM 批量队列提取。
"""
from __future__ import annotations
import re

DOMAIN_TAGS = {
    "python", "java", "javascript", "typescript", "rust", "go", "golang",
    "postgresql", "mysql", "sqlite", "redis", "mongodb",
    "docker", "kubernetes", "k8s", "nginx",
    "react", "vue", "angular", "node", "django", "flask", "fastapi",
    "linux", "macos", "windows", "wsl",
    "git", "github", "gitlab",
    "llm", "rag", "embedding", "bm25", "tf-idf", "transformer",
    "agent", "prompt", "mcp",
    "black", "ruff", "mypy", "pytest",
    "cursor", "vscode", "vim",
    "telegram", "discord", "slack",
    "hermes",
}

BLACKLIST = {
    "program", "tmp", "var", "etc", "usr", "bin", "opt", "home", "dev",
    "the", "is", "are", "was", "were", "be", "been", "being",
    "a", "an", "and", "or", "but", "if", "then", "else",
    "to", "of", "in", "on", "at", "by", "for", "with", "from",
    "this", "that", "these", "those", "it", "its",
}

_CHINESE_SURNAMES = "赵钱孙李周吴郑王冯陈褚卫蒋沈韩杨朱秦尤许何吕施张孔曹严华金魏陶姜戚谢邹喻柏水窦章云苏潘葛奚范彭郎鲁韦昌马苗凤花方俞任袁柳酆鲍史唐费廉岑薛雷贺倪汤滕殷罗毕郝邬安常乐于时傅皮卞齐康伍余元卜顾孟黄穆萧尹姚邵湛汪祁毛禹狄米贝明臧计伏成戴谈宋茅庞熊纪舒屈项祝董梁杜阮蓝闵席季麻强贾路娄危江童颜郭梅盛林刁钟徐邱骆高夏蔡田樊胡凌霍虞万支柯昝管卢莫经房裘缪干解应宗丁宣贲邓郁单杭洪包诸左石崔吉钮龚程嵇邢滑裴陆荣翁荀羊於惠甄曲家封芮羿储靳汲邴糜松井段富巫乌焦巴弓牧隗山谷车侯宓蓬全郗班仰秋仲伊宫"
_CN_NAME_RE = re.compile(rf"[{_CHINESE_SURNAMES}][\u4e00-\u9fff]{{1,3}}")
_EN_NAME_RE = re.compile(r"\b[A-Z][a-z]{2,}\b")


def extract_auto_tags(text: str) -> tuple[list[str], list[str]]:
    """B 类：词典命中规则直达 + 未命中词标记进 LLM 队列。

    返回 (known_tags, unknown_terms)。
    known_tags 由 DOMAIN_TAGS 和人名正则直接捕获。
    unknown_terms 是文本中的非词典技术候选词（如 "bun" "temporal"），
    由调用方 (llm_classifier) 攒批后调 LLM 提取。
    """
    if not text or not text.strip():
        return [], []
    text_lower = text.lower()
    tags: set[str] = set()

    # 1. 领域技术词（规则直达）
    for term in DOMAIN_TAGS:
        if term in text_lower:
            tags.add(term)

    # 2. 中文人名
    for m in _CN_NAME_RE.finditer(text):
        name = m.group(0)
        if name.lower() not in BLACKLIST:
            tags.add(name)

    # 3. 英文名
    for m in _EN_NAME_RE.finditer(text):
        name = m.group(0).lower()
        if name not in BLACKLIST and name not in DOMAIN_TAGS:
            tags.add(name)

    # 黑名单过滤
    tags = {t for t in tags if t.lower() not in BLACKLIST}

    # 分离已知和未知
    known = []
    for t in tags:
        is_domain = t in DOMAIN_TAGS
        is_cn_name = bool(_CN_NAME_RE.match(t))
        is_en_name = bool(_EN_NAME_RE.match(t) if not is_cn_name and not is_domain else False)
        if is_domain or is_cn_name or is_en_name:
            known.append(t)
        else:
            pass  # will be in unknown
    unknown = sorted(t for t in tags if t not in set(known))
    return sorted(known), unknown
