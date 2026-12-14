# ---------------------------------------------------------------- stack: Ruby

def ruby_dependencies(name: str, text: str):
    """The gems a `Gemfile` names; None for any other file."""
    if name != "Gemfile":
        return None
    return set(re.findall(r"(?m)^\s*gem\s+[\"']([^\"']+)[\"']", text))

STACK_MODULES.append(StackModule(
    "ruby", "Ruby",
    words=("rspec", "Gemfile"),
    markers=("Gemfile",),
    suppressions=(r"\brubocop:disable\b", r":nocov:"),
    reasoned=(r"\brubocop:disable\s+[A-Z]\w*/\w+",),
    floor_files=(r"\.rubocop\.yml", r"\.simplecov"),
    dependencies=lambda name, text: ruby_dependencies(name, text),
    failed=(r"\d+ examples?, [1-9]\d* failures?",),
))
