"""EBNF parser using recursive descent parsing."""
import re
from typing import List, Optional, Tuple
from core import Core, Rule, Grammar


class EBNFParser:
    """Parser for EBNF grammar files."""
    
    def __init__(self, text: str):
        self.text = text
        self.pos = 0
        self.length = len(text)
    
    def parse(self) -> Grammar:
        """Parse the entire EBNF grammar."""
        self.skip_whitespace()
        rules = []
        
        while self.pos < self.length:
            rule = self.parse_syntax_rule()
            rules.append(rule)
            self.skip_whitespace()
        
        if not rules:
            raise ValueError("No rules found in grammar")
        
        return Grammar(rules)
    
    def skip_whitespace(self):
        """Skip whitespace and comments."""
        while self.pos < self.length:
            # Skip block comments (* ... *)
            if self.pos < self.length - 1 and self.text[self.pos:self.pos+2] == "(*":
                self.pos += 2
                depth = 1
                while self.pos < self.length and depth > 0:
                    if self.pos < self.length - 1 and self.text[self.pos:self.pos+2] == "(*":
                        depth += 1
                        self.pos += 2
                    elif self.pos < self.length - 1 and self.text[self.pos:self.pos+2] == "*)":
                        depth -= 1
                        self.pos += 2
                    else:
                        self.pos += 1
            # Skip whitespace
            elif self.text[self.pos].isspace():
                self.pos += 1
            else:
                break
    
    def parse_syntax_rule(self) -> Rule:
        """Parse a syntax rule: meta-identifier = definitions-list ;"""
        name = self.parse_identifier()
        self.skip_whitespace()
        
        if self.pos >= self.length or self.text[self.pos] != '=':
            raise ValueError(f"Expected '=' after identifier at position {self.pos}")
        self.pos += 1
        self.skip_whitespace()
        
        definition = self.parse_definitions_list()
        self.skip_whitespace()
        
        if self.pos >= self.length or self.text[self.pos] != ';':
            raise ValueError(f"Expected ';' at end of rule at position {self.pos}")
        self.pos += 1
        
        return Rule(name, definition)
    
    def parse_definitions_list(self) -> Core:
        """Parse definitions-list: single-definition { '|' single-definition }"""
        # Check if this is an empty definitions list
        saved_pos = self.pos
        self.skip_whitespace()
        if (self.pos >= self.length or 
            self.text[self.pos] in (';', ']', '}', ')')):
            return Core.empty()
        self.pos = saved_pos
        
        definitions = [self.parse_single_definition()]
        self.skip_whitespace()
        
        while self.pos < self.length and self.text[self.pos] == '|':
            self.pos += 1
            self.skip_whitespace()
            definitions.append(self.parse_single_definition())
            self.skip_whitespace()
        
        if len(definitions) == 1:
            return definitions[0]
        return Core.choice(definitions)
    
    def parse_single_definition(self) -> Core:
        """Parse single-definition: term { ',' term }"""
        # Check if this is an empty definition (immediately followed by | or ;)
        saved_pos = self.pos
        self.skip_whitespace()
        if (self.pos >= self.length or 
            self.text[self.pos] in ('|', ';', ']', '}', ')')):
            return Core.empty()
        self.pos = saved_pos
        
        terms = [self.parse_term()]
        self.skip_whitespace()
        
        while self.pos < self.length and self.text[self.pos] == ',':
            self.pos += 1
            self.skip_whitespace()
            terms.append(self.parse_term())
            self.skip_whitespace()
        
        if len(terms) == 1:
            return terms[0]
        return Core.sequence(terms)
    
    def parse_term(self) -> Core:
        """Parse term: factor [ '-' terminal ]"""
        factor = self.parse_factor()
        self.skip_whitespace()
        
        if self.pos < self.length and self.text[self.pos] == '-':
            self.pos += 1
            self.skip_whitespace()
            terminal = self.parse_terminal()
            return Core.excluding(factor, terminal)
        
        return factor
    
    def parse_factor(self) -> Core:
        """Parse factor: [ integer '*' ] primary"""
        self.skip_whitespace()
        
        # Try to parse integer * pattern
        saved_pos = self.pos
        try:
            integer = self.parse_integer()
            self.skip_whitespace()
            if self.pos < self.length and self.text[self.pos] == '*':
                self.pos += 1
                self.skip_whitespace()
                primary = self.parse_primary()
                return Core.repeat(integer, primary)
        except:
            self.pos = saved_pos
        
        return self.parse_primary()
    
    def parse_primary(self) -> Core:
        """Parse primary: terminal | non-terminal"""
        # Try non-terminal first (it can start with brackets/parentheses/braces)
        saved_pos = self.pos
        try:
            return self.parse_non_terminal()
        except:
            self.pos = saved_pos
            return self.parse_terminal()
    
    def parse_non_terminal(self) -> Core:
        """Parse non-terminal: optional-sequence | repeated-sequence | grouped-sequence | meta-identifier"""
        self.skip_whitespace()
        
        if self.pos >= self.length:
            raise ValueError("Unexpected end of input")
        
        char = self.text[self.pos]
        
        if char == '[':
            return self.parse_optional_sequence()
        elif char == '{':
            return self.parse_repeated_sequence()
        elif char == '(':
            return self.parse_grouped_sequence()
        else:
            return Core.non_terminal(self.parse_identifier())
    
    def parse_terminal(self) -> Core:
        """Parse terminal: special-sequence | terminal-string | empty"""
        self.skip_whitespace()
        
        if self.pos >= self.length:
            return Core.empty()
        
        char = self.text[self.pos]
        
        if char == '?':
            return self.parse_special_sequence()
        elif char == "'" or char == '"':
            return self.parse_terminal_string()
        else:
            return Core.empty()
    
    def parse_optional_sequence(self) -> Core:
        """Parse optional-sequence: '[' definitions-list ']'"""
        if self.pos >= self.length or self.text[self.pos] != '[':
            raise ValueError(f"Expected '[' at position {self.pos}")
        self.pos += 1
        self.skip_whitespace()
        
        definition = self.parse_definitions_list()
        self.skip_whitespace()
        
        if self.pos >= self.length or self.text[self.pos] != ']':
            raise ValueError(f"Expected ']' at position {self.pos}")
        self.pos += 1
        
        return Core.optional(definition)
    
    def parse_repeated_sequence(self) -> Core:
        """Parse repeated-sequence: '{' definitions-list '}'"""
        if self.pos >= self.length or self.text[self.pos] != '{':
            raise ValueError(f"Expected '{{' at position {self.pos}")
        self.pos += 1
        self.skip_whitespace()
        
        definition = self.parse_definitions_list()
        self.skip_whitespace()
        
        if self.pos >= self.length or self.text[self.pos] != '}':
            raise ValueError(f"Expected '}}' at position {self.pos}")
        self.pos += 1
        
        return Core.zero_or_more(definition)
    
    def parse_grouped_sequence(self) -> Core:
        """Parse grouped-sequence: '(' definitions-list ')'"""
        if self.pos >= self.length or self.text[self.pos] != '(':
            raise ValueError(f"Expected '(' at position {self.pos}")
        self.pos += 1
        self.skip_whitespace()
        
        definition = self.parse_definitions_list()
        self.skip_whitespace()
        
        if self.pos >= self.length or self.text[self.pos] != ')':
            raise ValueError(f"Expected ')' at position {self.pos}")
        self.pos += 1
        
        return Core.nested(definition)
    
    def parse_terminal_string(self) -> Core:
        """Parse terminal-string: "'" character - "'" { character - "'" } "'" | '"' ..."""
        if self.pos >= self.length:
            raise ValueError("Unexpected end of input")
        
        quote_char = self.text[self.pos]
        if quote_char not in ("'", '"'):
            raise ValueError(f"Expected quote character at position {self.pos}")
        
        self.pos += 1
        content = []
        
        while self.pos < self.length:
            if self.text[self.pos] == quote_char:
                self.pos += 1
                break
            elif self.text[self.pos] == '\\' and self.pos + 1 < self.length:
                # Handle escape sequences
                self.pos += 1
                if self.text[self.pos] == 'n':
                    content.append('\n')
                elif self.text[self.pos] == 't':
                    content.append('\t')
                elif self.text[self.pos] == '\\':
                    content.append('\\')
                elif self.text[self.pos] == quote_char:
                    content.append(quote_char)
                else:
                    content.append(self.text[self.pos])
                self.pos += 1
            else:
                content.append(self.text[self.pos])
                self.pos += 1
        else:
            raise ValueError(f"Unterminated string starting at position {self.pos - len(content) - 1}")
        
        return Core.terminal(''.join(content))
    
    def parse_special_sequence(self) -> Core:
        """Parse special-sequence: '?' { character - '?' } '?'"""
        if self.pos >= self.length or self.text[self.pos] != '?':
            raise ValueError(f"Expected '?' at position {self.pos}")
        self.pos += 1
        
        content = []
        while self.pos < self.length and self.text[self.pos] != '?':
            content.append(self.text[self.pos])
            self.pos += 1
        
        if self.pos >= self.length:
            raise ValueError("Unterminated special sequence")
        
        self.pos += 1  # Skip closing '?'
        return Core.terminal(''.join(content))
    
    def parse_identifier(self) -> str:
        """Parse meta-identifier: letter { letter | decimal-digit }"""
        self.skip_whitespace()
        
        if self.pos >= self.length:
            raise ValueError("Unexpected end of input")
        
        if not self.text[self.pos].isalpha():
            raise ValueError(f"Expected letter at position {self.pos}, got '{self.text[self.pos]}'")
        
        identifier = []
        while self.pos < self.length:
            char = self.text[self.pos]
            if char.isalnum() or char == '-':
                identifier.append(char)
                self.pos += 1
            else:
                break
        
        return ''.join(identifier)
    
    def parse_integer(self) -> int:
        """Parse integer: decimal-digit { decimal-digit }"""
        self.skip_whitespace()
        
        if self.pos >= self.length or not self.text[self.pos].isdigit():
            raise ValueError(f"Expected digit at position {self.pos}")
        
        digits = []
        while self.pos < self.length and self.text[self.pos].isdigit():
            digits.append(self.text[self.pos])
            self.pos += 1
        
        return int(''.join(digits))


def parse_ebnf(text: str) -> Grammar:
    """Parse EBNF text and return a Grammar object."""
    parser = EBNFParser(text)
    return parser.parse()

