# ---------------------------------------------------------------- stack: Ruby

STACK_MODULES.append(StackModule(
    "ruby", "Ruby",
    words=("rspec", "Gemfile"),
    markers=("Gemfile",),
    failed=(r"\d+ examples?, [1-9]\d* failures?",),
))
