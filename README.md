# EBNF to Railroad Diagram

A Python tool to convert EBNF (Extended Backus-Naur Form) grammar files into interactive railroad diagrams.

## Installation

```bash
pip install -r requirements.txt
```

## Usage

### Graphical Interface (Default)

Run without arguments to open the graphical interface:

```bash
python main.py
```

This will open a GUI where you can:
- Enter your EBNF grammar directly in the text area
- Load an EBNF file from disk
- Generate and save HTML diagrams
- Automatically open the generated diagram in your browser

### Command-line usage

Convert an EBNF file to HTML:

```bash
python main.py -i EBNF.ebnf -o output/
```

### Watch mode

Watch for changes to EBNF files in the current directory:

```bash
python main.py -w
```

## Command-line options

- `-i, --input TARGET`: EBNF grammar file location (required)
- `-o, --output DIR`: Output directory (default: current directory)
- `-w, --watch`: Watch changes to any EBNF in the current directory

## Example

```bash
python main.py -i EBNF.ebnf
```

This will generate `EBNF.html` in the current directory with railroad diagrams for all rules in the grammar.

## Project Structure

- `main.py` - Main entry point and CLI
- `ebnf_parser.py` - EBNF parser implementation
- `core.py` - AST data structures and JavaScript conversion
- `html_generator.py` - HTML generation for railroad diagrams

