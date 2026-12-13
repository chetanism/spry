import io, re, sys, tokenize
words = [w for ws in ["vitest jest mocha ava playwright pnpm npm yarn npx bunx turbo tsc eslint oxlint prettier biome node_modules",
         "pytest unittest ruff mypy flake8 xdist testmon venv"] for w in ws.split()] + ["go test", "go.mod", "cargo", "Cargo.toml", "rspec", "Gemfile"]
def count(skip_doc):
    hits = set()
    for m in sys.argv[1:]:
        prev = None
        for tok in tokenize.generate_tokens(io.StringIO(open(m).read()).readline):
            if tok.type == tokenize.COMMENT: continue
            if tok.type in (tokenize.STRING, tokenize.NAME):
                if skip_doc and tok.type == tokenize.STRING and prev in (tokenize.INDENT, tokenize.NEWLINE, tokenize.NL, None) and tok.string.lstrip('rbuRBU').startswith(('"""', "'''")):
                    pass
                else:
                    for line_no, line in enumerate(tok.string.split("\n"), tok.start[0]):
                        if any(re.search(r"(?<![\w-])" + re.escape(w) + r"(?![\w-])", line, re.I) for w in words):
                            hits.add((m, line_no))
            if tok.type not in (tokenize.NL, tokenize.COMMENT): prev = tok.type
    return hits
a = count(False); b = count(True)
print("with docstrings", len(a), "without", len(b))
import collections; print(collections.Counter(m.split('/')[-1] for m, _ in b))
