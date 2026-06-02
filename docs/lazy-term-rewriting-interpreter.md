# The lazy term-rewriting interpreter

This document explains the execution model at the heart of `turing_machine`: what a *lazy
term-rewriting interpreter* is, why it is the natural way to run Turing's 1936
m-function notation, and exactly how the pieces fit together in this codebase.

---

## 1. The problem it solves

In most descriptions of a Turing machine, the "state" is a flat label drawn from a finite
set: `q0, q1, q2, …`. The transition table is a lookup keyed by `(state, symbol)`.

Turing's *actual* 1936 notation is richer. A state can be a **parameterised expression** —
what he calls an *m-function* — for example:

```
f(C, B, alpha)        pe(C, beta)        c1(e(C, B, alpha))
```

Here `f`, `pe`, `c1`, `e` are m-function names; the capital letters (`C`, `B`) stand for
*other m-configurations*, and the Greek letters (`alpha`, `beta`) stand for *symbols*.
These nest arbitrarily. Turing defines a small library of such functions (find a symbol,
erase it, copy it, compare two marked sequences, …) and builds real machines by *composing*
them.

The key sentence in §4 of the paper is that these skeleton tables are **abbreviations**:

> The complete table is obtained by repeated substitution in the skeleton tables.

So "running" such a machine is not a flat state-lookup. It is a process of **rewriting one
term into another** by substituting the values of parameters — *term rewriting*. The
interpreter's job is to perform that rewriting, step by step, while reading and writing the
tape.

---

## 2. What "term rewriting" means here

A **term** is a tree:

- a leaf — a literal symbol (`0`, `1`, `x`, `ə`), a symbol variable (`alpha`), or an
  m-configuration variable (`C`); or
- an **application** `name(arg₁, …, argₙ)` whose arguments are themselves terms.

In code (`terms.py`) these are the dataclasses `Sym`, `SVar`, `MVar`, `Atom`, and `MApp`
(application). The machine's *current state* is always a **ground** `MApp` — an application
whose arguments contain no unresolved variables.

A **rewrite step** takes the current term, finds the rule for its head (the outermost
function name + arity), binds that rule's formal parameters to the actual arguments, and
produces a new term. Repeating this is the whole computation. Two kinds of rule exist:

| Rule kind | In code | Effect |
|-----------|---------|--------|
| **Alias** (definitional) | `Alias` | Rewrites the term to another term. *No tape action.* This is a pure substitution, e.g. `e(B, α) ≡ e(e(B, α), B, α)`. |
| **Table** (tabular) | `Table` | Has rows that match the scanned tape symbol; the matching row runs operations (print / erase / move) and *then* rewrites the state to its `goto` term. |

Both are stored in a `Program`, keyed by `(name, arity)` so Turing's overloaded names
(`e/3` vs `e/2`, the several `ce`/`cp`/`cpe`) coexist.

---

## 3. What "lazy" means

There are two ways to handle "abbreviations are expanded by substitution":

### Eager (macro expansion, done ahead of time)

Expand *every* m-function into a finite flat table of ground states **before running**, then
run a trivial flat interpreter. This is exactly what Turing describes for producing the
"complete table" (and what `expand.py`'s `complete_table` / `to_program` do for encoding).

The catch is the one Turing himself flags: substitution can generate **infinitely many**
distinct state-terms. If you eagerly expand `p` defined via `p(…)`, you can get
`p`, `p(p(…))`, `p(p(p(…)))`, … without end. Eager expansion of an arbitrary machine may not
terminate, and even when it does it can blow up combinatorially.

### Lazy (rewrite on demand, during execution)

Don't pre-expand anything. Keep the state as a term and **rewrite it only when you actually
need to take a step**. You only ever materialise the terms the computation actually visits.
A machine that runs forever simply rewrites forever, one step at a time, in bounded memory —
it never tries to enumerate the whole (possibly infinite) state space.

`turing_machine` is lazy. This is the elegant fit for Turing's notation: it realises "repeated
substitution" *literally*, as the engine's main loop, and sidesteps the
infinite-expansion problem by construction.

---

## 4. How one step works (the algorithm)

The loop lives in `machine.py`. A single tape-acting step is:

```
1. scanned ← tape.read()                       # the symbol under the head (or None = blank)

2. RESOLVE ALIASES:                             # resolve_and_select()
     while head(state) names an Alias:
         env ← bind the alias's params to state's arguments
         state ← substitute(alias.body, env)    # pure rewrite, no tape action
     # now head(state) names a Table

3. env ← bind the Table's params to state's arguments

4. SELECT ROW:
     for each row in the table (in order):
         extra ← row.matcher.match(scanned, env)
         if extra is not None:                  # first match wins
             row_env ← env + extra              # 'extra' = freshly-bound symbol variables
             break
     else:
         raise Stuck                            # no instruction => undefined / circular

5. ACT: for op in row.ops:  op.apply(tape, row_env)   # print / erase / move L,R,N
        (collect any printed 0/1 into the output sequence)

6. REWRITE: state ← substitute(row.goto, row_env)     # the next state term
```

Steps 2 (alias resolution) and 6 (the `goto` substitution) are the term rewriting. Steps
4–5 are where rewriting meets the tape. Because resolution and selection are one pure
function (`resolve_and_select`), the static expander in `expand.py` reuses it unchanged.

### Binding: how arguments get their meaning

The subtle part is `bind_params` (`terms.py`). The current state is ground, but a bare
leaf like `x` is ambiguous: is it the literal **symbol** `x`, or a 0-ary
**m-configuration** named `x`? The answer is *deferred until the leaf is consumed*: it is
resolved by the **kind of the formal parameter** that receives it.

```
f(halt, missing, x)     bound against f's params (C, B, alpha):
    C (m-config var)  ← halt     becomes the configuration MApp('halt')
    B (m-config var)  ← missing  becomes the configuration MApp('missing')
    alpha (sym var)   ← x        becomes the symbol 'x'
```

`is_symbol_var` (Greek name) and `is_m_config_var` (upper-case initial) drive this. This is
why the engine needs no separate symbol/state namespace table — and why an m-function name
must never collide with a tape symbol.

### Matching and fresh variables

A row's `Matcher` (`table.py`) inspects the scanned symbol and returns either `None` (no
match) or a dict of **freshly bound symbol variables**. Most matchers bind nothing
(`Literal`, `Negated`, `AnySymbol`, `BlankSquare`, `Always`). The interesting one is
`FreshVar`: a Greek letter in a row that is *not* a formal parameter binds whatever symbol
was scanned. This is Turing's "the last line stands for the totality of lines obtainable by
replacing β by any symbol" — e.g. the copy primitive `c1(C): beta -> pe(C, beta)` reads the
current symbol *as* `beta` and then prints `beta` at the end. The freshly bound `beta` is
added to `row_env`, so the `goto` substitution in step 6 carries it forward.

---

## 5. A worked example

Take `e(B, alpha)` — "erase every `alpha`". It is defined entirely by aliases plus the tiny
tabular primitives `f`, `f1`, `f2`, `e1`:

```
e(B, α)        ≡ e(e(B, α), B, α)            # alias (erase first, then repeat)
e(C, B, α)     ≡ f(e1(C, B, α), B, α)        # alias (find α, then erase it)
e1(C, B, α):   always -> erase -> C          # tabular: blank the square, go to C
f(C, B, α):    ...tabular: walk to the leftmost α, then -> C; if none -> B...
```

Running `e(done, x)` on a tape rewrites like this (alias steps are free; only tabular steps
touch the tape):

```
e(done, x)
  → e(e(done, x), done, x)            # alias: outer e/2
  → f(e1(e(done, x), done, x), done, x)   # alias: e/3
  → ... f walks left to ə, scans right, lands on the first 'x' ...   [tabular steps]
  → e1(e(done, x), done, x)           # f found x, goes to its C target
  → (erase the x) ; then -> e(done, x)    [tabular step + rewrite]
  → e(done, x)                        # back to the start term: find the NEXT x
  → ...                               # repeat until f finds no x, then -> B = done
```

Notice the state term `e(e(done, x), done, x)` was built on demand and discarded; it was
never part of a precomputed table. That is laziness in action.

---

## 6. Lazy vs. eager in this repo

Both strategies are present, by design:

- **Lazy** — the live interpreter (`Machine` in `machine.py`). Used for *running* machines,
  including ones that never halt. Bounded memory; rewrites only visited terms.
- **Eager** — `expand.py` (`complete_table`, `to_program`). Used for *analysis*: it
  enumerates the reachable ground states and produces a flat, m-function-free machine. This
  is what feeds `encode.py` to compute Turing's Standard Description / Description Number,
  and it is the basis of the test that proves *a machine and its full expansion compute the
  same sequence*. It only terminates because the example machines have a finite reachable
  state set — exactly the precondition the lazy interpreter does not require.

The fact that the eager expansion and the lazy run agree (see `tests/test_expand.py` and the
`expansion.feature` acceptance scenario) is the practical demonstration that the lazy
rewriting model is faithful to Turing's "repeated substitution".

---

## 7. Why this design

- **Faithful.** The engine *is* "repeated substitution"; there is no separate compilation
  step that could diverge from the paper's semantics.
- **Total within bounds.** Non-terminating machines (the normal case for computing an
  infinite sequence) run fine; `run` stops on a `figures=` target or a `max_steps=` cap, and
  an undefined configuration is reported as `Stuck` rather than hanging.
- **Open/closed.** Operations and matchers are `Protocol`s, so new behaviours drop in
  without touching the loop. Aliases vs. tables are distinguished only by their registry
  entry type, so the library can be extended purely as data.

---

## Appendix: Bibliography

Material that builds the background needed to fully understand this interpreter, grouped by
the concept it supports. Free / online sources are preferred and marked **(free)**.

### A. The domain — Turing machines and computability

- **A. M. Turing, "On Computable Numbers, with an Application to the Entscheidungsproblem"
  (1936).** The primary source for the m-configuration / m-function notation this project
  implements (§§1–7). In this repo as `Turing_Paper_1936.pdf`; also online **(free)**:
  <https://www.cs.virginia.edu/~robins/Turing_Paper_1936.pdf>
- **Charles Petzold, *The Annotated Turing* (Wiley, 2008).** A line-by-line walkthrough of
  the 1936 paper, including the skeleton tables and the universal machine. The single most
  directly relevant book; the canonical m-function tables in `stdlib.py` follow it.
- **Stanford Encyclopedia of Philosophy, "Turing Machines" (free):**
  <https://plato.stanford.edu/entries/turing-machine/> — and "The Church–Turing Thesis":
  <https://plato.stanford.edu/entries/church-turing/>
- **Michael Sipser, *Introduction to the Theory of Computation*.** Standard text for Turing
  machines, the universal machine, and (un)decidability. Lectures by Sipser himself are
  free on **MIT OpenCourseWare 18.404J (Fall 2020)**:
  <https://ocw.mit.edu/courses/18-404j-theory-of-computation-fall-2020/video_galleries/video-lectures/>
  — YouTube playlist:
  <https://www.youtube.com/playlist?list=PLUl4u3cNGP60_JNv2MmK3wkOt9syvfQWY>

### B. Interpreters and the substitution model of evaluation

These explain "a program state is an expression you rewrite", which is the substitution
model the engine uses for the `goto`/alias steps.

- **Abelson & Sussman, *Structure and Interpretation of Computer Programs* (SICP).** The
  *substitution model* of evaluation (§1.1.5) and the metacircular evaluator (Ch. 4) are the
  conceptual core. Full text online **(free)**: <https://sarabander.github.io/sicp/html/>
  and the MIT PDF <https://web.mit.edu/6.001/6.037/sicp.pdf>. Spanish translation **(free)**:
  <https://github.com/CesarBallardini/sicp-spanish>. The classic **MIT 6.001 (1986) video
  lectures** by Abelson & Sussman are on MIT OCW / YouTube.
- **Robert Nystrom, *Crafting Interpreters* (free):** <https://craftinginterpreters.com/> —
  builds a tree-walking interpreter from scratch; the "evaluate this AST node" mindset maps
  directly onto `resolve_and_select` + `substitute`.
- **Shriram Krishnamurthi, *Programming Languages: Application and Interpretation* (PLAI)
  (free):** <https://www.plai.org/> — interpreters, substitution vs. environments, and how
  language features are understood by implementing them.

### C. Term rewriting systems — the formal model

- **Franz Baader & Tobias Nipkow, *Term Rewriting and All That* (Cambridge, 1998).** The
  standard introduction: abstract reduction systems, normal forms, termination, confluence.
  Overview/landing page: <https://www.cambridge.org/core/books/term-rewriting-and-all-that/71768055278D0DEF4FFC74722DE0D707>
- **Terese, *Term Rewriting Systems* (Cambridge, 2003).** The comprehensive reference, if you
  want depth on reduction strategies and orthogonality.
- **Wikipedia, "Rewriting" (free):** <https://en.wikipedia.org/wiki/Rewriting> — a serviceable,
  link-rich starting point for abstract reduction systems and term rewriting vocabulary.

### D. Reduction strategies — the "lazy" part

Why "lazy" (rewrite on demand / outermost-first) differs from "eager" (reduce arguments /
expand first). The classic setting is the λ-calculus and functional languages.

- **Stanford Encyclopedia of Philosophy, "The Lambda Calculus" (free):**
  <https://plato.stanford.edu/entries/lambda-calculus/> — reduction, normal forms,
  normal-order vs. applicative-order reduction.
- **Wikipedia, "Evaluation strategy" (free):**
  <https://en.wikipedia.org/wiki/Evaluation_strategy> — concise contrast of call-by-value
  (eager), call-by-name, and call-by-need (lazy).
- **Benjamin C. Pierce, *Types and Programming Languages* (MIT Press, 2002).** Rigorous
  operational semantics and evaluation strategies (call-by-value / call-by-name); the
  small-step rewriting relation here is the formal cousin of our step loop.
- **Graham Hutton, *Programming in Haskell* (2nd ed.)** for lazy evaluation in practice
  (<https://people.cs.nott.ac.uk/pszgmh/pih.html>), with the **Computerphile** explainer
  "Infinite Data Structures: To Infinity & Beyond!" **(free):**
  <https://www.youtube.com/watch?v=bnRNiE_OVWA> — laziness lets you compute with structures
  you never fully materialise, exactly why our interpreter can run non-terminating machines.
- **Computerphile, "Turing Machines Explained" (free).** Short, accessible Turing-machine
  primers on the University of Nottingham's Computerphile channel:
  <https://www.youtube.com/user/Computerphile> (search the channel for "Turing Machine").

### E. Representing and matching terms in Python (implementation basics)

- **PEP 636 – Structural Pattern Matching: Tutorial (free):**
  <https://peps.python.org/pep-0636/> — the `match`/`case` used throughout `terms.py` to
  deconstruct term nodes (the practical stand-in for algebraic-data-type pattern matching).
- **Python `dataclasses` documentation (free):**
  <https://docs.python.org/3/library/dataclasses.html> — frozen dataclasses model the term
  AST and operation/matcher records.

### Reading order suggestion

If starting cold: SEP "Turing Machines" → Petzold (or the 1936 paper) for the domain →
SICP §1.1.5 for the substitution model → Wikipedia "Evaluation strategy" for lazy vs. eager
→ Baader & Nipkow ch. 1–2 for the formal rewriting vocabulary. Then re-read sections 3–5 of
this document.
