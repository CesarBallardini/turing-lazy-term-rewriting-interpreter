"""The term model for m-configuration expressions, plus a parser and substitution.

A machine's *state* is a term. A *configuration* (a runnable state) is a ground
:class:`MApp` whose arguments are :class:`Sym` / :class:`Atom` leaves or nested ground
:class:`MApp` s -- i.e. it contains no unresolved variables.

The leaf kinds are distinguished only where it matters: an :class:`Atom` is a bare
lower-case token whose meaning (a 0-ary m-configuration *or* a literal symbol) is decided
by the kind of the formal parameter that ultimately receives it.
"""

from dataclasses import dataclass, field

from .symbols import Symbol, is_m_config_var, is_symbol_var


@dataclass(frozen=True, slots=True)
class Sym:
    """A literal tape symbol occurring as a term argument."""

    value: Symbol


@dataclass(frozen=True, slots=True)
class SVar:
    """A symbol variable (small Greek letter)."""

    name: str


@dataclass(frozen=True, slots=True)
class MVar:
    """An m-configuration variable (capital German letter)."""

    name: str


@dataclass(frozen=True, slots=True)
class Atom:
    """A bare lower-case leaf; its kind is resolved by the receiving parameter."""

    name: str


type Term = Sym | SVar | MVar | Atom | MApp


@dataclass(frozen=True, slots=True)
class MApp:
    """Application of an m-function / m-configuration to arguments."""

    name: str
    args: tuple[Term, ...] = ()


@dataclass(slots=True)
class Bindings:
    """The values bound to a table's formal parameters while a row executes."""

    symbols: dict[str, Symbol] = field(default_factory=dict)
    m_configs: dict[str, MApp] = field(default_factory=dict)

    def with_symbols(self, extra: dict[str, Symbol]) -> Bindings:
        """Return a copy with ``extra`` symbol bindings merged in (row-local fresh vars)."""
        if not extra:
            return self
        return Bindings(symbols={**self.symbols, **extra}, m_configs=self.m_configs)


# --------------------------------------------------------------------------- parsing


def _tokenize(text: str) -> list[str]:
    out: list[str] = []
    token: list[str] = []
    for ch in text:
        if ch in '(),':
            if token:
                out.append(''.join(token))
                token = []
            if not ch.isspace():
                out.append(ch)
        elif ch.isspace():
            if token:
                out.append(''.join(token))
                token = []
        else:
            token.append(ch)
    if token:
        out.append(''.join(token))
    return out


def _leaf(name: str) -> Term:
    if is_symbol_var(name):
        return SVar(name)
    if is_m_config_var(name):
        return MVar(name)
    return Atom(name)


def _parse(tokens: list[str], i: int) -> tuple[Term, int]:
    if i >= len(tokens):
        raise ValueError('unexpected end of term')
    name = tokens[i]
    if name in '(),':
        raise ValueError(f'unexpected {name!r} in term')
    i += 1
    if i < len(tokens) and tokens[i] == '(':
        i += 1
        args: list[Term] = []
        arg, i = _parse(tokens, i)
        args.append(arg)
        while i < len(tokens) and tokens[i] == ',':
            arg, i = _parse(tokens, i + 1)
            args.append(arg)
        if i >= len(tokens) or tokens[i] != ')':
            raise ValueError(f'missing ) in term {tokens!r}')
        return MApp(name, tuple(args)), i + 1
    return _leaf(name), i


def parse_term(text: str) -> Term:
    """Parse a term such as ``f(C, B, alpha)`` or ``pe(C, beta)`` or ``q``."""
    tokens = _tokenize(text)
    if not tokens:
        raise ValueError('empty term')
    term, i = _parse(tokens, 0)
    if i != len(tokens):
        raise ValueError(f'trailing tokens in term {text!r}')
    return term


# ------------------------------------------------------------------------ operations


def format_term(term: Term) -> str:
    """Render a term back to its textual form."""
    match term:
        case Sym(value):
            return value
        case Atom(name) | SVar(name) | MVar(name):
            return name
        case MApp(name, args):
            if not args:
                return name
            return f'{name}({", ".join(format_term(a) for a in args)})'


def substitute(term: Term, env: Bindings) -> Term:
    """Replace variables in ``term`` using ``env``; the result is ground."""
    match term:
        case Sym() | Atom():
            return term
        case SVar(name):
            return Sym(env.symbols[name])
        case MVar(name):
            return env.m_configs[name]
        case MApp(name, args):
            return MApp(name, tuple(substitute(a, env) for a in args))


def as_config(term: Term) -> MApp:
    """Coerce a ground term used in configuration position into an :class:`MApp`."""
    match term:
        case MApp():
            return term
        case Atom(name):
            return MApp(name, ())
        case _:
            raise TypeError(f'not a configuration: {format_term(term)}')


def _resolve_symbol(arg: Term) -> Symbol:
    match arg:
        case Sym(value):
            return value
        case Atom(name):
            return name
        case _:
            raise TypeError(f'expected a symbol argument, got {format_term(arg)}')


def _resolve_m_config(arg: Term) -> MApp:
    match arg:
        case MApp():
            return arg
        case Atom(name):
            return MApp(name, ())
        case _:
            raise TypeError(f'expected an m-configuration argument, got {format_term(arg)}')


def bind_params(params: tuple[str, ...], args: tuple[Term, ...]) -> Bindings:
    """Bind a table's formal ``params`` to the actual (ground) ``args`` of a configuration.

    Each parameter's kind disambiguates its argument: a symbol variable consumes a symbol,
    an m-configuration variable consumes a sub-configuration.
    """
    if len(params) != len(args):
        raise ValueError(f'arity mismatch: params={params} args={args}')
    symbols: dict[str, Symbol] = {}
    m_configs: dict[str, MApp] = {}
    for param, arg in zip(params, args, strict=True):
        if is_symbol_var(param):
            symbols[param] = _resolve_symbol(arg)
        else:
            m_configs[param] = _resolve_m_config(arg)
    return Bindings(symbols=symbols, m_configs=m_configs)
