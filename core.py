"""Core data structures and conversion to JavaScript."""
from dataclasses import dataclass
from typing import List, Union, Optional
from enum import Enum


class CoreType(Enum):
    """Types of Core AST nodes."""
    EMPTY = "Empty"
    TERMINAL = "Terminal"
    NON_TERMINAL = "NonTerminal"
    REPEAT = "Repeat"
    NESTED = "Nested"
    OPTIONAL = "Optional"
    ONE_OR_MORE = "OneOrMore"
    ZERO_OR_MORE = "ZeroOrMore"
    ONE_OR_MORE_SEP = "OneOrMoreSep"
    ZERO_OR_MORE_SEP = "ZeroOrMoreSep"
    EXCLUDING = "Excluding"
    SEQUENCE = "Sequence"
    CHOICE = "Choice"


@dataclass
class Core:
    """Core AST node representing EBNF grammar elements."""
    type: CoreType
    value: Optional[str] = None
    children: Optional[List['Core']] = None
    repeat_count: Optional[int] = None
    left: Optional['Core'] = None
    right: Optional['Core'] = None

    @staticmethod
    def empty():
        return Core(CoreType.EMPTY)

    @staticmethod
    def terminal(text: str):
        return Core(CoreType.TERMINAL, value=text)

    @staticmethod
    def non_terminal(text: str):
        return Core(CoreType.NON_TERMINAL, value=text)

    @staticmethod
    def repeat(n: int, child: 'Core'):
        return Core(CoreType.REPEAT, repeat_count=n, children=[child])

    @staticmethod
    def nested(child: 'Core'):
        return Core(CoreType.NESTED, children=[child])

    @staticmethod
    def optional(child: 'Core'):
        return Core(CoreType.OPTIONAL, children=[child])

    @staticmethod
    def one_or_more(child: 'Core'):
        return Core(CoreType.ONE_OR_MORE, children=[child])

    @staticmethod
    def zero_or_more(child: 'Core'):
        return Core(CoreType.ZERO_OR_MORE, children=[child])

    @staticmethod
    def one_or_more_sep(child: 'Core', sep: 'Core'):
        return Core(CoreType.ONE_OR_MORE_SEP, children=[child, sep])

    @staticmethod
    def zero_or_more_sep(child: 'Core', sep: 'Core'):
        return Core(CoreType.ZERO_OR_MORE_SEP, children=[child, sep])

    @staticmethod
    def excluding(left: 'Core', right: 'Core'):
        return Core(CoreType.EXCLUDING, left=left, right=right)

    @staticmethod
    def sequence(children: List['Core']):
        return Core(CoreType.SEQUENCE, children=children)

    @staticmethod
    def choice(children: List['Core']):
        return Core(CoreType.CHOICE, children=children)


@dataclass
class Rule:
    """EBNF rule with a name and definition."""
    name: str
    definition: Core
    annotation: Optional[str] = None


@dataclass
class Grammar:
    """Complete EBNF grammar containing multiple rules."""
    rules: List[Rule]


def escape_and_quote(text: str) -> str:
    """Escape and quote a string for JavaScript."""
    # Escape quotes and backslashes
    escaped = text.replace('\\', '\\\\').replace("'", "\\'").replace('"', '\\"')
    
    # Use single quotes if no single quotes, otherwise use double quotes
    if "'" not in text:
        return f"'{escaped}'"
    else:
        return f'"{escaped}"'


def to_js(core: Core) -> str:
    """Convert a Core AST node to JavaScript code."""
    if core.type == CoreType.EMPTY:
        return "''"
    
    elif core.type == CoreType.TERMINAL:
        return escape_and_quote(core.value)
    
    elif core.type == CoreType.NON_TERMINAL:
        return f"NonTerminal({escape_and_quote(core.value)})"
    
    elif core.type == CoreType.REPEAT:
        if core.repeat_count == 0:
            return to_js(Core.empty())
        elif core.repeat_count == 1:
            return to_js(core.children[0])
        else:
            # Convert to sequence of repeated children
            repeated = [core.children[0]] * core.repeat_count
            return to_js(Core.sequence(repeated))
    
    elif core.type == CoreType.NESTED:
        return to_js(core.children[0])
    
    elif core.type == CoreType.OPTIONAL:
        return f"Optional({to_js(core.children[0])})"
    
    elif core.type == CoreType.ONE_OR_MORE:
        return f"OneOrMore({to_js(core.children[0])})"
    
    elif core.type == CoreType.ZERO_OR_MORE:
        return f"ZeroOrMore({to_js(core.children[0])})"
    
    elif core.type == CoreType.ONE_OR_MORE_SEP:
        return f"OneOrMore({to_js(core.children[0])}, {to_js(core.children[1])})"
    
    elif core.type == CoreType.ZERO_OR_MORE_SEP:
        return f"ZeroOrMore({to_js(core.children[0])}, {to_js(core.children[1])})"
    
    elif core.type == CoreType.EXCLUDING:
        # Handle excluding: meta-identifier - terminal-string
        if (core.left.type == CoreType.NON_TERMINAL and 
            core.right.type == CoreType.TERMINAL):
            combined = f"{core.left.value} - {core.right.value}"
            return f"NonTerminal({escape_and_quote(combined)})"
        else:
            return "'Semantic error. Only allowed: <meta-identifier - terminal-string>'"
    
    elif core.type == CoreType.SEQUENCE:
        js_children = [to_js(child) for child in core.children]
        return f"Sequence({', '.join(js_children)})"
    
    elif core.type == CoreType.CHOICE:
        js_children = [to_js(child) for child in core.children]
        return f"Choice(0, {', '.join(js_children)})"
    
    else:
        raise ValueError(f"Unknown Core type: {core.type}")


def simplify(core: Core) -> Core:
    """Simplify a Core AST node recursively."""
    simplified = simplify_once(core)
    if simplified == core:
        return core
    return simplify(simplified)


def simplify_once(core: Core) -> Core:
    """Apply one simplification step to a Core AST node."""
    if core.type == CoreType.EXCLUDING:
        if (core.left.type == CoreType.NON_TERMINAL and 
            core.right.type == CoreType.TERMINAL):
            combined = f"{core.left.value} - {core.right.value}"
            return Core.non_terminal(combined)
        else:
            return Core.terminal("Semantic error. Only allowed: <meta-identifier - terminal-string>")
    
    elif core.type == CoreType.CHOICE:
        if len(core.children) == 1:
            return simplify_once(core.children[0])
        return Core.choice([simplify_once(child) for child in core.children])
    
    elif core.type == CoreType.SEQUENCE:
        if len(core.children) == 1:
            return simplify_once(core.children[0])
        
        # Pattern: Sequence(x, ZeroOrMore(Sequence(y, z)))
        # If x == z, convert to OneOrMoreSep(x, y)
        if (len(core.children) == 2 and 
            core.children[1].type == CoreType.ZERO_OR_MORE and
            core.children[1].children[0].type == CoreType.SEQUENCE and
            len(core.children[1].children[0].children) == 2):
            x = simplify_once(core.children[0])
            y = simplify_once(core.children[1].children[0].children[0])
            z = simplify_once(core.children[1].children[0].children[1])
            if x == z:
                return Core.one_or_more_sep(x, y)
        
        # Pattern: Sequence(x, ZeroOrMore(y))
        # If x == y, convert to OneOrMore(x)
        if (len(core.children) == 2 and 
            core.children[1].type == CoreType.ZERO_OR_MORE):
            x = simplify_once(core.children[0])
            y = simplify_once(core.children[1].children[0])
            if x == y:
                return Core.one_or_more(x)
        
        return Core.sequence([simplify_once(child) for child in core.children])
    
    elif core.type == CoreType.REPEAT:
        return Core.repeat(core.repeat_count, simplify_once(core.children[0]))
    
    elif core.type == CoreType.NESTED:
        return Core.nested(simplify_once(core.children[0]))
    
    elif core.type == CoreType.OPTIONAL:
        return Core.optional(simplify_once(core.children[0]))
    
    elif core.type == CoreType.ONE_OR_MORE:
        return Core.one_or_more(simplify_once(core.children[0]))
    
    elif core.type == CoreType.ZERO_OR_MORE:
        return Core.zero_or_more(simplify_once(core.children[0]))
    
    elif core.type == CoreType.ONE_OR_MORE_SEP:
        return Core.one_or_more_sep(
            simplify_once(core.children[0]),
            simplify_once(core.children[1])
        )
    
    elif core.type == CoreType.ZERO_OR_MORE_SEP:
        return Core.zero_or_more_sep(
            simplify_once(core.children[0]),
            simplify_once(core.children[1])
        )
    
    else:
        return core


def simplify_rule(rule: Rule) -> Rule:
    """Simplify a rule's definition."""
    return Rule(rule.name, simplify(rule.definition), rule.annotation)


def simplify_grammar(grammar: Grammar) -> Grammar:
    """Simplify all rules in a grammar."""
    return Grammar([simplify_rule(rule) for rule in grammar.rules])


def grammar_to_js(grammar: Grammar) -> List[tuple]:
    """Convert a grammar to a list of (name, js_code) tuples."""
    return [(rule.name, f"Diagram({to_js(rule.definition)}).addTo()") 
            for rule in grammar.rules]

